import os,time,threading,logging,hmac,multiprocessing as mp,queue,signal
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI,HTTPException,Header
from pydantic import BaseModel
from engine import available,probe,path_for,process,DATA,TIMEOUT
log=logging.getLogger("worker")
secret=os.getenv("WORKER_SECRET","")
api=os.getenv("API_URL","http://api:3000")
class Cancelled(Exception):pass
def execute(job,events):
    if hasattr(os,"setsid"):os.setsid()
    def progress(p,s):events.put(("progress",p,s))
    try:
        result=process(job,progress);events.put(("done",result))
    except Exception as exc:events.put(("error",str(exc)[:800]))
def kill_tree(child):
    if child.is_alive():
        if hasattr(os,"killpg"):
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:child.kill()
        else:child.kill()
    child.join(timeout=5)
def worker(stop):
    ctx=mp.get_context("spawn")
    with httpx.Client(base_url=api,headers={"x-worker-secret":secret},timeout=10,trust_env=False) as c:
        while not stop.is_set():
            try:
                res=c.post("/internal/claim");res.raise_for_status();job=res.json()
                if not job:stop.wait(2);continue
                uid=job["_id"];lease=job["lease"];last=0
                def update(p,stage,**kw):
                    nonlocal last
                    r=c.post(f"/internal/{uid}/update",json={"lease":lease,"progress":p,"stage":stage,**kw});r.raise_for_status();last=time.monotonic()
                    if r.json().get("cancel") or stop.is_set():raise Cancelled()
                child=None;events=None
                try:
                    update(0,"Starting")
                    events=ctx.Queue();child=ctx.Process(target=execute,args=(job,events));child.start()
                    start=time.monotonic();progress=0;stage="Loading / processing";finished=False
                    while not finished:
                        if time.monotonic()-start>TIMEOUT:raise TimeoutError("Job exceeded timeout")
                        if stop.is_set():raise Cancelled()
                        try:
                            item=events.get(timeout=.5)
                            if item[0]=="progress":progress=max(progress,item[1]);stage=item[2]
                            elif item[0]=="error":raise RuntimeError(item[1])
                            elif item[0]=="done":
                                out,report=item[1]
                                update(99,"Completed",status="completed",output=out,report=report);finished=True
                        except queue.Empty:
                            if not child.is_alive():raise RuntimeError("Worker process exited unexpectedly")
                        if not finished and time.monotonic()-last>2:update(progress,stage)
                except Exception as exc:
                    status="cancelled" if isinstance(exc,Cancelled) else "failed"
                    if child:kill_tree(child)
                    for f in DATA.glob(uid+".*"):f.unlink(missing_ok=True)
                    try:update(0,status.capitalize(),status=status,error=str(exc)[:800])
                    except Exception:pass
                    log.warning("Job %s %s: %s",uid,status,type(exc).__name__)
                finally:
                    if child:kill_tree(child)
                    if events:events.close()
            except Exception:log.exception("Queue unavailable");stop.wait(3)
@asynccontextmanager
async def lifespan(app):
    stop=threading.Event()
    if os.getenv("RUN_WORKER","true")=="true":
        if not secret or len(secret)<32:raise RuntimeError("Set WORKER_SECRET")
        t=threading.Thread(target=worker,args=(stop,),daemon=True);t.start()
    yield
    stop.set()
app=FastAPI(title="VisionStudio worker",lifespan=lifespan)
@app.get("/health")
def health():return {"ok":True}
@app.get("/capabilities")
def capabilities():return {"available":available()}
class Probe(BaseModel):file:str
@app.post("/probe")
def inspect(body:Probe,x_worker_secret:str=Header(default="")):
    if not secret or not hmac.compare_digest(secret,x_worker_secret):raise HTTPException(403)
    try:return probe(path_for(body.file))
    except Exception:raise HTTPException(400,"Invalid media")
