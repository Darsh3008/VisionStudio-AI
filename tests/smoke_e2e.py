"""Opt-in live service smoke test. Creates two temporary test accounts and generated media."""
import os,time,tempfile,subprocess,uuid
from pathlib import Path
import httpx
base=os.getenv("SMOKE_URL","http://localhost:8080")
origin=os.getenv("SMOKE_ORIGIN",base)
def assert_ok(r):
    assert r.is_success,(r.status_code,r.text[:300]);return r
def post(c,p,**kwargs):return c.post(p,headers={"Origin":origin},**kwargs)
with tempfile.TemporaryDirectory() as tmp, httpx.Client(base_url=base,timeout=30,trust_env=False) as c,httpx.Client(base_url=base,timeout=30,trust_env=False) as other:
    source=Path(tmp)/"fixture.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=size=160x120:rate=15","-t","2","-c:v","libx264",str(source)],check=True)
    for client in [c,other]:
        assert_ok(post(client,"/api/auth/register",json={"email":f"smoke-{uuid.uuid4().hex}@example.test","password":"Test-only-password-123"}))
        assert_ok(client.get("/api/auth/me"))
    tools=assert_ok(c.get("/api/tools")).json()
    assert next(t for t in tools if t["id"]=="trim")["available"]
    with source.open("rb") as f:
        v=assert_ok(post(c,"/api/videos",files={"video":("fixture.mp4",f,"video/mp4")})).json()
    assert other.get(f"/api/videos/{v['_id']}/media").status_code==404
    assert c.get(f"/api/videos/{v['_id']}/media",headers={"Range":"bytes=0-127"}).status_code==206
    j=assert_ok(post(c,"/api/jobs",json={"tool":"trim","videoId":v["_id"],"params":{"start":0,"duration":1}})).json()
    for _ in range(75):
        jobs=assert_ok(c.get("/api/jobs")).json()
        state=next(x for x in jobs if x["_id"]==j["_id"])
        if state["status"] in ("completed","failed","cancelled"):break
        time.sleep(1)
    assert state["status"]=="completed",state
    assert state["progress"]==100
    assert other.get(f"/api/jobs/{j['_id']}/output").status_code==404
    out=assert_ok(c.get(f"/api/jobs/{j['_id']}/output"))
    target=Path(tmp)/"result.mp4";target.write_bytes(out.content)
    result=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(target)],text=True)
    assert abs(float(result)-1)<.2
    assert c.post("/api/jobs",json={"tool":"trim","params":{}}).status_code==403
    assert_ok(c.delete(f"/api/jobs/{j['_id']}",headers={"Origin":origin}))
    assert_ok(c.delete(f"/api/videos/{v['_id']}",headers={"Origin":origin}))
    assert_ok(post(c,"/api/auth/logout"));assert c.get("/api/auth/me").status_code==401
print("PASS live API: registration, cookie session, upload, range streaming, ownership, queue, worker processing, download, origin guard, deletion and logout")
