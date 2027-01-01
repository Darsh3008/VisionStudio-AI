"""Media processing engine. Inputs are validated by the API; no shell execution."""
import os, json, subprocess, time, threading, queue, tempfile, re, shutil, importlib.util
from pathlib import Path
DATA=Path(os.getenv("DATA_DIR","/data"))
TIMEOUT=int(os.getenv("JOB_TIMEOUT","1800"))
def path_for(name):
    if not name or Path(name).name!=name: raise ValueError("Invalid media path")
    return DATA/name
def probe(p):
    r=subprocess.run(["ffprobe","-v","error","-protocol_whitelist","file,pipe","-format_whitelist","mov,matroska,avi,mpegts,mpeg,flv,ogg","-show_format","-show_streams","-of","json",str(p)],capture_output=True,text=True,timeout=15,check=True)
    d=json.loads(r.stdout)
    if not any(s["codec_type"]=="video" for s in d["streams"]): raise ValueError("No video stream")
    duration=float(d["format"].get("duration",0))
    if not 0<duration<=7200: raise ValueError("Invalid duration or duration exceeds two hours")
    return d
def info(p):
    d=probe(p); v=next(s for s in d["streams"] if s["codec_type"]=="video")
    return d,v,float(d["format"]["duration"]),any(s["codec_type"]=="audio" for s in d["streams"])
def run(args, duration, update, timeout=TIMEOUT):
    """Drain both pipes and report actual encoded time; cancellation kills process."""
    p=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
    q=queue.Queue(); err=[]
    def reader():
        for line in p.stdout:q.put(line)
    def errors():
        for line in p.stderr:
            err.append(line)
            if len(err)>2000:del err[:1000]
    threads=[threading.Thread(target=fn,daemon=True) for fn in (reader,errors)]
    for t in threads:t.start()
    start=time.monotonic();last=0;progress=0
    try:
        while p.poll() is None or not q.empty():
            if time.monotonic()-start>timeout:raise TimeoutError("Processing timed out")
            try:
                line=q.get(timeout=.2)
                if line.startswith("out_time_us="):
                    try:progress=max(progress,min(98,100*int(line.split("=")[1])/1e6/max(duration,.01)))
                    except ValueError:pass
            except queue.Empty:pass
            if time.monotonic()-last>1:
                update(progress,"Processing");last=time.monotonic()
        for t in threads:t.join(timeout=2)
        if p.returncode:raise RuntimeError("Media engine failed: "+''.join(err)[-700:])
        update(99,"Finalizing")
        return ''.join(err)
    finally:
        if p.poll() is None:p.kill();p.wait()
        for t in threads:t.join(timeout=2)
        p.stdout.close();p.stderr.close()
def ffmpeg(args,duration,update):
    safe=[]
    for a in args:
        if a=="-i":safe.extend(["-protocol_whitelist","file,pipe"])
        safe.append(a)
    return run(["ffmpeg","-hide_banner","-nostdin","-y","-threads","2","-filter_threads","2","-filter_complex_threads","2","-progress","pipe:1","-nostats",*map(str,safe)],duration,update)
def write_report(name,data):
    path_for(name).write_text(json.dumps(data,indent=2,default=str));return name
def atempo(speed):
    parts=[]
    while speed>2:parts.append("atempo=2");speed/=2
    while speed<.5:parts.append("atempo=0.5");speed*=2
    return ",".join(parts+[f"atempo={speed}"])
def process(job,update):
    tool=job["tool"];p=job.get("params",{});id=str(job["_id"]); report=id+".json"
    if tool=="generate":return generate(job,update)
    src=path_for(job["input"]);d,v,dur,audio=info(src)
    if tool=="metadata":return None,write_report(report,d)
    if tool in {"motion","face","objects","track","lip","pose","hands","flow","ocr"}:return vision(job,update)
    if tool=="subtitles":return transcribe(job,update)
    if tool=="understand":return understand(job,update)
    if tool=="ai-upscale":return ai_upscale(job,update)
    out=id+".mp4";args=["-i",src];vf=[];af=[];extra=[];video=True;encode=True
    if tool in {"trim","split","audio-trim"}:
        if p["start"]>=dur:raise ValueError("Start is beyond video duration")
        args += ["-ss",p["start"],"-t",p["duration"]];dur=min(p["duration"],dur-p["start"])
    elif tool=="crop":vf=[f"crop={p['width']}:{p['height']}:{p['x']}:{p['y']}"]
    elif tool=="resize":vf=[f"scale={p['width']}:{p['height']}:force_original_aspect_ratio=decrease,pad={p['width']}:{p['height']}:(ow-iw)/2:(oh-ih)/2"]
    elif tool=="rotate":vf=[{"90":"transpose=1","180":"hflip,vflip","270":"transpose=2"}[p["angle"]]]
    elif tool=="flip":vf=["hflip" if p["axis"]=="horizontal" else "vflip"]
    elif tool=="compress":pass
    elif tool=="convert":out=id+"."+p["format"]
    elif tool=="speed":
        vf=[f"setpts=PTS/{p['speed']}"];af=[atempo(p["speed"])];dur/=p["speed"]
    elif tool=="reverse":
        if dur>60:raise ValueError("Reverse limited to 60 seconds")
        vf=["reverse"];af=["areverse"]
    elif tool=="freeze":vf=[f"tpad=stop_mode=clone:stop_duration={p['seconds']}"];dur+=p["seconds"]
    elif tool=="loop":args=["-stream_loop",p["loops"]-1,"-i",src];dur*=p["loops"]
    elif tool=="frame":
        out=id+".png";args += ["-ss",p["time"],"-frames:v","1","-an"];encode=False
    elif tool=="fade":vf=[f"fade=t=in:st=0:d={p['seconds']}"]
    elif tool=="color":vf=[f"eq=brightness={p['brightness']}:contrast={p['contrast']}:saturation={p['saturation']}"]
    elif tool=="text":
        # Use a controlled pathname, never interpolate user text into filters.
        t=path_for(id+".txt");t.write_text(p["text"])
        vf=[f"drawtext=textfile={t}:expansion=none:fontcolor=white:fontsize=32:box=1:boxcolor=black@0.5:x=24:y=h-th-24"]
    elif tool=="mask":
        x,y,w,h=[int(p[k]) for k in ("x","y","width","height")]
        if x+w>v["width"] or y+h>v["height"]:raise ValueError("Blur area exceeds frame")
        args+=["-filter_complex",f"[0:v]split[a][b];[b]crop={w}:{h}:{x}:{y},boxblur=10[blur];[a][blur]overlay={x}:{y}[v]","-map","[v]","-map","0:a?"]
    elif tool=="upscale":vf=[f"scale=-2:{p['height']}:flags=lanczos"]
    elif tool=="sharp":vf=[f"unsharp=5:5:{p['amount']}"]
    elif tool=="denoise":vf=[f"hqdn3d={p['strength']}"]
    elif tool=="lowlight":vf=[f"eq=gamma={p['gamma']}"]
    elif tool=="fps":vf=[f"minterpolate=fps={p['fps']}:mi_mode=mci"]
    elif tool=="stabilize":vf=["deshake"]
    elif tool=="deflicker":vf=["deflicker"]
    elif tool in {"extract-audio","audio-trim","audio-denoise","normalize"}:
        if not audio:raise ValueError("Video contains no audio")
        out=id+".wav";video=False;extra=["-vn","-c:a","pcm_s16le"]
        if tool=="audio-denoise":af=["afftdn"]
        if tool=="normalize":af=["loudnorm"]
    elif tool in {"scene","silence"}:
        if tool=="silence" and not audio:raise ValueError("Video contains no audio")
        filterargs=["-vf",f"select='gt(scene,{p['threshold']})',showinfo","-an"] if tool=="scene" else ["-af","silencedetect=noise=-35dB:d=0.5","-vn"]
        logs=ffmpeg([*args,*filterargs,"-f","null","-"],dur,update)
        events=[float(x) for x in re.findall(r"pts_time:([\d.]+)",logs)] if tool=="scene" else [{"type":k,"seconds":float(n)} for k,n in re.findall(r"silence_(start|end): ([\d.]+)",logs)]
        return None,write_report(report,{"tool":tool,"events":events})
    elif tool in {"merge","pip"}:
        second=path_for(job["second"]);_,v2,dur2,audio2=info(second);args += ["-i",second]
        if tool=="pip":args+=["-filter_complex","[1:v]scale=iw/3:-2[p];[0:v][p]overlay=W-w-20:H-h-20:shortest=0[v]","-map","[v]","-map","0:a?","-t",dur]
        else:
            w,h=v["width"]//2*2,v["height"]//2*2
            filters=f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30[v0];[1:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30[v1];"
            for i,(has,length) in enumerate([(audio,dur),(audio2,dur2)]):
                filters+=f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={length}[a{i}];" if has else f"anullsrc=r=48000:cl=stereo,atrim=duration={length}[a{i}];"
            filters+="[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
            args+=["-filter_complex",filters,"-map","[v]","-map","[a]"];dur+=dur2
    else:raise ValueError("Tool not implemented")
    if vf:args+=["-vf",",".join(vf)]
    if af and audio:args+=["-af",",".join(af)]
    if video and encode:
        if out.endswith(".webm"):extra+=["-c:v","libvpx-vp9","-b:v","0","-crf","32","-c:a","libopus"]
        else:extra+=["-c:v","libx264","-preset","fast","-crf",str(p.get("crf",23)),"-pix_fmt","yuv420p","-c:a","aac"]
        if out.endswith((".mp4",".mov")):extra+=["-movflags","+faststart"]
    try:
        ffmpeg([*args,*extra,path_for(out)],dur,update)
        return out,None
    finally:
        if tool=="text":t.unlink(missing_ok=True)

def available():
    import importlib.util as u
    tools=json.loads((Path(__file__).parent.parent/"shared/tools.json").read_text())
    ids=[t["id"] for t in tools if t["status"]=="ready" and shutil.which("ffmpeg") and shutil.which("ffprobe")]
    cv=u.find_spec("cv2") is not None
    if cv:
        import cv2
        ids+=["motion","flow"]
        if hasattr(cv2,"CascadeClassifier"):ids.append("face")
    if cv and u.find_spec("ultralytics") and Path(os.getenv("YOLO_WEIGHTS","/models/yolo11n.pt")).is_file():ids+=["objects","track"]
    if cv and u.find_spec("mediapipe"):
        try:
            import mediapipe as mp
            if hasattr(mp,"solutions"):ids+=["lip","pose","hands"]
        except (ImportError,AttributeError):pass
    if cv and shutil.which("tesseract"):ids+=["ocr"]
    if u.find_spec("faster_whisper") and Path(os.getenv("WHISPER_MODEL","/models/whisper")).is_dir():ids+=["subtitles"]
    if cv and os.getenv("GEMINI_API_KEY"):ids+=["understand"]
    if os.getenv("GENERATION_URL") and os.getenv("GENERATION_TOKEN"):ids+=["generate"]
    if shutil.which(os.getenv("REALESRGAN_BIN","realesrgan-ncnn-vulkan")) and Path(os.getenv("REALESRGAN_MODELS","/models/realesrgan")).is_dir():ids+=["ai-upscale"]
    return ids

def vision(job,update):
    import cv2,numpy as np
    tool=job["tool"];p=job["params"];id=str(job["_id"]);src=path_for(job["input"])
    cap=cv2.VideoCapture(str(src));fps=cap.get(cv2.CAP_PROP_FPS);w=int(cap.get(3));h=int(cap.get(4));total=int(cap.get(7))
    if not cap.isOpened() or not fps or not w or not h:raise ValueError("Cannot decode video")
    if w*h>3840*2160:raise ValueError("Vision processing limited to 4K input")
    temp=path_for(id+".avi");writer=cv2.VideoWriter(str(temp),cv2.VideoWriter_fourcc(*"MJPG"),fps,(w,h))
    if not writer.isOpened():raise RuntimeError("Cannot open video writer")
    prev=None;events=[];n=0;last=0;start=time.monotonic();last_lip=None;model=None;ids=set()
    try:
        if tool=="face":model=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
        if tool in {"objects","track"}:
            from ultralytics import YOLO
            model=YOLO(os.getenv("YOLO_WEIGHTS","/models/yolo11n.pt"))
        if tool in {"lip","pose","hands"}:
            import mediapipe as mp
            if tool=="lip":model=mp.solutions.face_mesh.FaceMesh(max_num_faces=1,refine_landmarks=True)
            if tool=="pose":model=mp.solutions.pose.Pose()
            if tool=="hands":model=mp.solutions.hands.Hands(max_num_hands=2)
        while True:
            ok,frame=cap.read()
            if not ok:break
            if time.monotonic()-start>TIMEOUT:raise TimeoutError("Vision processing timed out")
            gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY);event={"time":round(n/fps,3)}
            if tool=="face":
                faces=model.detectMultiScale(gray,1.1,5)
                for x,y,a,b in faces:cv2.rectangle(frame,(x,y),(x+a,y+b),(100,240,50),2)
                event["faces"]=len(faces)
            elif tool=="motion" and prev is not None:
                diff=cv2.absdiff(gray,prev);mask=cv2.threshold(diff,p["threshold"],255,cv2.THRESH_BINARY)[1]
                event["motion_fraction"]=float(np.count_nonzero(mask)/mask.size)
                contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
                for c in contours:
                    if cv2.contourArea(c)>300:
                        x,y,a,b=cv2.boundingRect(c);cv2.rectangle(frame,(x,y),(x+a,y+b),(100,240,50),2)
            elif tool=="flow" and prev is not None:
                flow=cv2.calcOpticalFlowFarneback(prev,gray,None,.5,3,15,3,5,1.2,0)
                mag,ang=cv2.cartToPolar(flow[...,0],flow[...,1]);hsv=np.zeros_like(frame);hsv[...,0]=ang*90/np.pi;hsv[...,1]=255;hsv[...,2]=cv2.normalize(mag,None,0,255,cv2.NORM_MINMAX);frame=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR);event["mean_motion"]=float(mag.mean())
            elif tool in {"objects","track"}:
                r=(model.track(frame,persist=True,tracker="bytetrack.yaml",conf=p["confidence"],verbose=False) if tool=="track" else model.predict(frame,conf=p["confidence"],verbose=False))[0]
                frame=r.plot();event["detections"]=[{"class":r.names[int(b.cls.item())],"confidence":float(b.conf.item()),"xyxy":b.xyxy[0].tolist(),"id":int(b.id.item()) if b.id is not None else None} for b in r.boxes]
                ids.update(x["id"] for x in event["detections"] if x["id"] is not None)
            elif tool in {"lip","pose","hands"}:
                rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB);r=model.process(rgb)
                if tool=="lip":
                    event["face_found"]=bool(r.multi_face_landmarks)
                    if r.multi_face_landmarks:
                        lm=r.multi_face_landmarks[0].landmark
                        def pt(i):return np.array([lm[i].x*w,lm[i].y*h])
                        ratio=float(np.linalg.norm(pt(13)-pt(14))/max(1,np.linalg.norm(pt(61)-pt(291))))
                        delta=abs(ratio-last_lip) if last_lip is not None else 0;last_lip=ratio
                        event.update(mouth_ratio=ratio,movement=delta,likely_activity=delta>=p["threshold"])
                        for i in [13,14,61,291,0,17]:cv2.circle(frame,tuple(pt(i).astype(int)),3,(0,255,200),-1)
                        cv2.putText(frame,"Mouth movement" if event["likely_activity"] else "Low movement",(20,40),cv2.FONT_HERSHEY_SIMPLEX,.8,(0,255,200),2)
                    else:last_lip=None
                elif tool=="pose":
                    event["pose_found"]=bool(r.pose_landmarks)
                    if r.pose_landmarks:mp.solutions.drawing_utils.draw_landmarks(frame,r.pose_landmarks,mp.solutions.pose.POSE_CONNECTIONS)
                else:
                    event["hands"]=len(r.multi_hand_landmarks or [])
                    for lm in r.multi_hand_landmarks or []:mp.solutions.drawing_utils.draw_landmarks(frame,lm,mp.solutions.hands.HAND_CONNECTIONS)
            elif tool=="ocr" and n%max(1,int(fps))==0:
                ok,img=cv2.imencode(".png",frame)
                result=subprocess.run(["tesseract","stdin","stdout"],input=img.tobytes(),capture_output=True,timeout=20)
                event["text"]=result.stdout.decode(errors="replace").strip()
            writer.write(frame);prev=gray;n+=1
            if len(events)<20000 and len(event)>1:events.append(event)
            if time.monotonic()-last>1:update(min(85,85*n/max(total,1)),"Analyzing frames");last=time.monotonic()
    finally:
        cap.release();writer.release()
        if model and hasattr(model,"close"):model.close()
    out=id+".mp4";ffmpeg(["-i",temp,"-i",src,"-map","0:v","-map","1:a?","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",path_for(out)],n/fps,lambda q,s:update(85+q*.14,"Encoding annotations"));temp.unlink(missing_ok=True)
    return out,write_report(id+".json",{"tool":tool,"frames":n,"fps":fps,"unique_track_ids":len(ids),"events":events,"events_capped":len(events)>=20000,"note":"Estimates, not verified facts. Lip motion is not confirmed speech."})
def transcribe(job,update):
    from faster_whisper import WhisperModel
    model=WhisperModel(os.getenv("WHISPER_MODEL","/models/whisper"),device="cpu",compute_type="int8")
    segments,meta=model.transcribe(str(path_for(job["input"])))
    result=[];lines=[]
    def stamp(s):
        ms=int(s*1000);return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
    for i,s in enumerate(segments,1):
        result.append({"start":s.start,"end":s.end,"text":s.text})
        lines.append(f"{i}\n{stamp(s.start)} --> {stamp(s.end)}\n{s.text.strip()}\n")
        update(min(98,s.end/max(meta.duration,.1)*100),"Transcribing")
    out=str(job["_id"])+".srt";path_for(out).write_text("\n".join(lines))
    return out,write_report(str(job["_id"])+".json",{"language":meta.language,"segments":result})
def understand(job,update):
    import cv2,base64,httpx
    if not job["params"].get("consent"):raise ValueError("External provider consent required")
    cap=cv2.VideoCapture(str(path_for(job["input"])));total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));fps=cap.get(cv2.CAP_PROP_FPS);parts=[{"text":job["params"]["prompt"]+" Answer using the sampled frames only; indicate uncertainty and cite timestamps."}]
    try:
        for i in range(12):
            frame_no=int(max(0,total-1)*i/11);cap.set(cv2.CAP_PROP_POS_FRAMES,frame_no);ok,frame=cap.read()
            if ok:
                frame=cv2.resize(frame,(640,max(1,int(frame.shape[0]*640/frame.shape[1]))));_,img=cv2.imencode(".jpg",frame);parts.extend([{"text":f"Timestamp {frame_no/max(fps,.1):.2f}s"},{"inline_data":{"mime_type":"image/jpeg","data":base64.b64encode(img).decode()}}])
            update(i*5,"Sampling frames")
    finally:cap.release()
    if len(parts)==1:raise ValueError("No frames decoded")
    model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
    r=httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",headers={"x-goog-api-key":os.environ["GEMINI_API_KEY"]},json={"contents":[{"parts":parts}]},timeout=90)
    r.raise_for_status();response=r.json();answer="".join(p.get("text","") for c in response.get("candidates",[]) for p in c.get("content",{}).get("parts",[]))
    if not answer:raise RuntimeError("Provider returned no answer")
    return None,write_report(str(job["_id"])+".json",{"answer":answer,"method":"12 sampled frames, no audio; may miss events"})
def generate(job,update):
    import httpx
    if not job["params"].get("consent"):raise ValueError("External provider consent required")
    # Contract: configured trusted endpoint returns raw MP4 bytes, not a fabricated URL.
    out=str(job["_id"])+".mp4";target=path_for(out)
    with httpx.stream("POST",os.environ["GENERATION_URL"],headers={"Authorization":"Bearer "+os.environ["GENERATION_TOKEN"]},json={"prompt":job["params"]["prompt"]},timeout=90) as r:
        r.raise_for_status()
        if "video/mp4" not in r.headers.get("content-type",""):raise ValueError("Provider must return video/mp4")
        size=0
        with target.open("wb") as f:
            for chunk in r.iter_bytes():
                size+=len(chunk)
                if size>250*1024*1024:raise ValueError("Generation output too large")
                f.write(chunk);update(0,"Receiving generated video")
    probe(target)
    return out,write_report(str(job["_id"])+".json",{"generated":True,"provider":"Configured endpoint"})
def ai_upscale(job,update):
    src=path_for(job["input"]);_,_,dur,_=info(src);scale=job["params"]["scale"];out=str(job["_id"])+".mp4"
    with tempfile.TemporaryDirectory(dir=DATA) as folder:
        root=Path(folder);frames=root/"frames";up=root/"up";frames.mkdir();up.mkdir()
        ffmpeg(["-i",src,"-an",frames/"%08d.png"],dur,lambda p,s:update(p*.2,"Extracting frames"))
        count=len(list(frames.glob("*.png")))
        for i,f in enumerate(sorted(frames.glob("*.png"))):
            run([os.getenv("REALESRGAN_BIN","realesrgan-ncnn-vulkan"),"-i",str(f),"-o",str(up/f.name),"-s",scale,"-m",os.getenv("REALESRGAN_MODELS","/models/realesrgan"),"-n","realesrgan-x4plus"],1,lambda p,s:update(20+65*i/max(1,count),"AI upscaling"),timeout=120)
            update(20+65*(i+1)/max(1,count),"AI upscaling")
        _,v,_,_=info(src);fps=v["avg_frame_rate"]
        ffmpeg(["-framerate",fps,"-i",up/"%08d.png","-i",src,"-map","0:v","-map","1:a?","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",path_for(out)],dur,lambda p,s:update(85+p*.14,"Encoding"))
    return out,None
