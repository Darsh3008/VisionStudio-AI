import json
from pathlib import Path
tools=[]
def add(id,name,group,engine,fields=[],status="ready",note="",input=True):
    tools.append(dict(id=id,name=name,group=group,engine=engine,fields=fields,status=status,note=note,input=input))
def num(id,label,default,min,max,step=1): return dict(id=id,label=label,type="number",default=default,min=min,max=max,step=step)
def choice(id,label,default,options): return dict(id=id,label=label,type="select",default=default,options=options)
def txt(id,label,default=""): return dict(id=id,label=label,type="text",default=default)
g="Editor"
add("trim","Trim video",g,"FFmpeg",[num("start","Start (sec)",0,0,7200,.1),num("duration","Duration (sec)",5,.1,7200,.1)])
add("split","Split / extract segment",g,"FFmpeg",[num("start","Start (sec)",0,0,7200,.1),num("duration","Duration (sec)",5,.1,7200,.1)])
add("merge","Merge videos",g,"FFmpeg",[dict(id="second",label="Second video",type="video",default="")])
add("crop","Crop video",g,"FFmpeg",[num("width","Width",640,16,7680,2),num("height","Height",360,16,4320,2),num("x","Left",0,0,7680),num("y","Top",0,0,4320)])
add("resize","Resize / aspect ratio",g,"FFmpeg",[num("width","Width",1280,16,7680,2),num("height","Height",720,16,4320,2)])
add("rotate","Rotate",g,"FFmpeg",[choice("angle","Angle","90",["90","180","270"])])
add("flip","Flip",g,"FFmpeg",[choice("axis","Direction","horizontal",["horizontal","vertical"])])
add("compress","Compress",g,"FFmpeg",[num("crf","Quality loss (CRF)",28,18,40)])
add("convert","Convert format",g,"FFmpeg",[choice("format","Format","mp4",["mp4","webm","mkv","mov"])])
add("speed","Speed control",g,"FFmpeg",[num("speed","Speed multiplier",1.5,.25,4,.25)])
add("reverse","Reverse",g,"FFmpeg",note="Limited to 60 seconds to control memory.")
add("freeze","Freeze last frame",g,"FFmpeg",[num("seconds","Freeze seconds",2,1,30)])
add("loop","Loop video",g,"FFmpeg",[num("loops","Total repeats",2,2,5)])
add("frame","Extract frame",g,"FFmpeg",[num("time","Timestamp (sec)",0,0,7200,.1)])
add("fade","Fade transition",g,"FFmpeg",[num("seconds","Fade in duration",1,.1,10,.1)])
add("color","Color correction / grading",g,"FFmpeg",[num("brightness","Brightness",0,-.5,.5,.05),num("contrast","Contrast",1,.5,2,.1),num("saturation","Saturation",1,0,3,.1)])
add("text","Text overlay / watermark",g,"FFmpeg",[txt("text","Overlay text","VisionStudio")])
add("mask","Privacy blur region",g,"FFmpeg",[num("x","Left",0,0,7680),num("y","Top",0,0,4320),num("width","Width",200,16,7680,2),num("height","Height",100,16,4320,2)])
add("pip","Picture-in-picture / composite",g,"FFmpeg",[dict(id="second",label="Second video",type="video",default="")])
g="Enhance"
add("upscale","Resolution upscale",g,"FFmpeg",[choice("height","Output height","1080",["720","1080","1440","2160","4320"])],note="Lanczos scaling, not AI-generated detail.")
add("sharp","Sharpen / mild deblur",g,"FFmpeg",[num("amount","Strength",1,0,2,.1)])
add("denoise","Denoise / artifact reduction",g,"FFmpeg",[num("strength","Strength",4,1,12)])
add("lowlight","Low-light enhancement",g,"FFmpeg",[num("gamma","Gamma",1.5,1,3,.1)])
add("fps","Interpolate frames",g,"FFmpeg",[choice("fps","Target FPS","60",["30","60","120"])],note="Motion-compensated interpolation, not RIFE.")
add("stabilize","Stabilize video",g,"FFmpeg")
add("deflicker","Reduce flicker",g,"FFmpeg")
add("ai-upscale","AI super-resolution",g,"Real-ESRGAN",[choice("scale","Scale","2",["2","4"])],"optional","Requires configured Real-ESRGAN executable and model files.")
g="Detect"
add("motion","Motion detection",g,"OpenCV",[num("threshold","Sensitivity threshold",20,1,100)],"optional","Requires opencv-python-headless.")
add("face","Face detection",g,"OpenCV",[],"optional","Haar cascade; no identity recognition.")
add("objects","Object / person / vehicle / animal detection",g,"YOLO",[num("confidence","Confidence",.4,.1,.95,.05)],"optional","Requires Ultralytics and local YOLO weights.")
add("lip","LipTrace · speaking activity",g,"MediaPipe",[num("threshold","Movement threshold",.025,.005,.2,.005)],"optional","Face landmarks; movement is not confirmed speech.")
add("pose","Human pose estimation",g,"MediaPipe",[],"optional")
add("hands","Hand landmarks",g,"MediaPipe",[],"optional")
add("ocr","Text detection / OCR",g,"Tesseract",[],"optional")
add("scene","Scene change detection",g,"FFmpeg",[num("threshold","Scene threshold",.35,.1,.9,.05)])
g="Track"
add("track","Multi-object tracking / counting",g,"YOLO + ByteTrack",[num("confidence","Confidence",.4,.1,.95,.05)],"optional")
add("flow","Optical flow visualization",g,"OpenCV",[],"optional")
g="Audio"
add("extract-audio","Extract audio",g,"FFmpeg")
add("audio-trim","Trim audio",g,"FFmpeg",[num("start","Start",0,0,7200,.1),num("duration","Duration",5,.1,7200,.1)])
add("audio-denoise","Audio noise reduction",g,"FFmpeg")
add("normalize","Normalize audio volume",g,"FFmpeg")
add("silence","Detect silence",g,"FFmpeg")
add("subtitles","Speech-to-text / subtitles",g,"faster-whisper",[],"optional","Requires local Whisper model and audio.")
g="Analyze"
add("metadata","Video metadata / quality report",g,"FFprobe")
add("understand","Video Q&A / summary",g,"Gemini",[txt("prompt","Question","Summarize the video and identify key events."),dict(id="consent",label="Allow sampled frames to be sent to Gemini",type="checkbox",default=False)],"optional","Requires GEMINI_API_KEY and explicit consent.")
g="Generate"
add("generate","Text-to-video",g,"Configured provider",[txt("prompt","Video prompt"),dict(id="consent",label="Send prompt to configured provider",type="checkbox",default=False)],"optional","Requires a compatible generation endpoint.",False)
for group, names in {
"Editor":["Multi-track timeline","Undo / redo clip editing","Batch processing"],
"Enhance":["AI deblurring (Restormer)","AI denoising (FastDVDnet)","AI colorization (DeOldify)","RIFE frame interpolation","HDR restoration","Face restoration","Scratch removal"],
"Detect":["Consent-based face recognition","Visual speech recognition","Eye blink detection","Gaze estimation","Facial expression classification","Gesture recognition","Body / object segmentation (SAM 2)","Number plate OCR","Action recognition","Fall detection","Deepfake detection","Anomaly detection","Depth estimation"],
"Track":["Single-object tracking","Face / body / hand tracking","Tracking trajectories","Automatic object-following crop"],
"Generate":["Image-to-video","Video-to-video","AI background removal / replacement","Object removal / inpainting","Outpainting","Style transfer","Lip sync","Talking avatars","Motion transfer","AI animation","3D reconstruction","Automatic reframing"],
"Audio":["Audio replacement / merging","Vocal / music separation","Subtitle translation","Speaker diarization","Silence removal","Text-to-speech","Audio-video sync"],
"Analyze":["Semantic video search","Highlight extraction","Chapter generation","Content moderation","Sports analysis","Exercise posture feedback","Event detection","Automatic tagging"]}.items():
    for name in names: add("planned-"+str(len(tools)),name,group,"Planned",[],"planned","Not implemented in this release.")
Path(__file__).with_name("tools.json").write_text(json.dumps(tools,indent=2))
