"""Optional Playwright UI test; install playwright and Chromium on test host."""
import os,uuid,tempfile,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=os.getenv("SMOKE_URL","http://localhost:8080")
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
    src=Path(tmp)/"sample.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=size=160x120:rate=15","-t","2","-c:v","libx264",str(src)],check=True)
    args={"headless":True}
    if os.getenv("CHROMIUM_PATH"):args["executable_path"]=os.environ["CHROMIUM_PATH"]
    b=p.chromium.launch(**args)
    page=b.new_page(viewport={"width":1440,"height":900})
    page.goto(base)
    page.get_by_role("button",name="New here? Create account").click()
    page.get_by_role("textbox",name="Email address").fill(f"browser-{uuid.uuid4().hex}@example.test")
    page.get_by_label("Password",exact=True).fill("Test-only-password-123")
    page.get_by_role("button",name="Create account",exact=True).click()
    expect(page.get_by_role("heading",name="Video, reimagined.")).to_be_visible(timeout=30000)
    if os.getenv("SMOKE_SCREENSHOT"):page.screenshot(path=os.environ["SMOKE_SCREENSHOT"],full_page=True)
    page.locator('input[type=file]').set_input_files(str(src))
    expect(page.get_by_role("status").filter(has_text="Video uploaded")).to_be_visible(timeout=30000)
    page.get_by_role("button",name="Editor",exact=True).click()
    page.get_by_role("button",name="Trim video",exact=False).click()
    page.get_by_label("Duration (sec)").fill("1")
    page.get_by_role("button",name="Run processing").click()
    expect(page.get_by_role("heading",name="Processing queue")).to_be_visible()
    page.get_by_role("button",name="View result").click(timeout=60000)
    expect(page.get_by_role("link",name="Download output")).to_be_visible()
    expect(page.locator(".compare video")).to_have_count(2)
    page.set_viewport_size({"width":390,"height":844})
    expect(page.get_by_role("heading",name="Processing queue")).to_be_visible()
    b.close()
print("PASS browser: registration, upload, editor selection, submit, queue, result preview and mobile layout")
