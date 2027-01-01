# VisionStudio AI

A full-stack video processing **MVP** with a React/Vite workspace, Express/MongoDB API, Python/FastAPI media worker, real FFmpeg and OpenCV pipelines, and configuration-dependent AI adapters. Its 100-entry catalog explicitly separates working paths, optional integrations and future work. This is not a completed commercial video editor or a production security certification.

## 1. Run with Docker on Windows, macOS or Linux

Install Docker Desktop (or Docker Engine + Compose v2). Extract the ZIP and open a terminal in `VisionStudio-AI`.

PowerShell:
```powershell
Copy-Item .env.example .env
# Generate two independent secrets (copy each output into .env).
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
notepad .env
docker compose up --build -d
docker compose logs -f
```

Linux/macOS:
```bash
cp .env.example .env
openssl rand -hex 32
openssl rand -hex 32
# Paste the two different values into JWT_SECRET and WORKER_SECRET in .env.
docker compose up --build -d
docker compose logs -f
```

Visit **http://localhost:8080**. Create an account (password 10–72 characters), upload a short MP4, choose Editor → Trim video, enter the start and duration, submit, and check Processing queue. View the result and download the actual processed file. For a detection test, choose Detect → Motion detection. Use the tool catalog to see which integrations are currently available.

Stop: `docker compose down`. Keep named volumes to retain your videos and accounts. `docker compose down -v` destroys that data.

## 2. Development without Docker

Install Python 3.11, Node 22+, FFmpeg with libx264/drawtext, Tesseract (optional) and MongoDB locally. Create a shared writable directory (absolute path). Use three terminal sessions and set the variables in **both backend and worker terminals**.

Backend:
```bash
cd backend
npm ci
export JWT_SECRET='<32+ character random secret>'
export WORKER_SECRET='<different 32+ character random secret>'
export MONGO_URI='mongodb://127.0.0.1:27017/visionstudio'
export DATA_DIR='/absolute/path/to/data'
export APP_ORIGIN='http://localhost:5173'
export WORKER_URL='http://127.0.0.1:8000/capabilities'
npm start
```
Worker:
```bash
cd ai-service
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export WORKER_SECRET='<same worker secret>'
export DATA_DIR='/absolute/path/to/data'
export API_URL='http://127.0.0.1:3000'
uvicorn service:app --port 8000
```
Frontend:
```bash
cd frontend
npm ci
npm run dev
```
Open http://localhost:5173. Windows PowerShell: set environment variables with `$env:NAME="value"` and activate with `.venv\Scripts\Activate.ps1`. Never expose the internal worker or MongoDB to the internet.

## 3. Architecture

```
Browser ── same-origin Nginx ── Express API ── MongoDB
                                  │             (accounts, assets, job state)
                                  │
                     shared private media volume
                                  │
                   FastAPI worker ── FFmpeg/OpenCV/models
```

MongoDB is used as a persistent job queue: the worker atomically claims queued jobs, starts an isolated child processing process, sends heartbeats and real progress, and persists terminal state. The worker monitors cancellation and hard timeout and kills the Linux process group. The browser polls the API every four seconds. No Redis, Celery or WebSockets are required for this first deployment. Multiple workers may claim jobs, although scaling and concurrency races need further testing. Each worker executes one job at a time.

No uploaded content is stored in MongoDB. Media stays in the shared volume and is served with ownership checks. Generated reports are JSON, with event CSV available in the UI.

## 4. Optional AI tools

The catalog checks installed packages, weight paths and configured provider credentials. This is a prerequisite check, not a guarantee a model runs on the current hardware.

- **YOLO / ByteTrack:** set OPTIONAL_AI=true, rebuild worker, and place compatible licensed Ultralytics weights at `models/yolo11n.pt`. Object detection and tracking require PyTorch and inference resources. Review Ultralytics licensing before commercial use.
- **MediaPipe LipTrace, pose, hands:** OPTIONAL_AI=true installs legacy MediaPipe 0.10.21. LipTrace currently tracks one visible face, measuring normalized lip aperture changes per frame. Chewing, facial movement and head motion can cause false positives; no speech transcript or identity inference is provided.
- **Whisper subtitles:** place a local faster-whisper/CTranslate2 model in `models/whisper`. Uses CPU int8 by default. Produces SRT plus JSON. No automatic download.
- **Real-ESRGAN:** supply the trusted NCNN/Vulkan executable in the worker PATH (or REALESRGAN_BIN) and model files in REALESRGAN_MODELS. A custom worker image and a compatible Vulkan GPU may be required. The adapter extracts frames, runs the enhancer, and re-encodes with original audio. Frame extraction can consume significant disk space. Not installed in base Docker image.
- **Gemini video Q&A:** set GEMINI_API_KEY and GEMINI_MODEL in .env and restart worker. It sends up to 12 timestamped JPEG frames (no audio) only when the user explicitly checks consent. Provider errors are reported; results can miss events between samples.
- **Text-to-video:** GENERATION_URL and GENERATION_TOKEN must refer to your own trusted, compatible service. It must accept POST JSON {"prompt":"..."} with Bearer auth and return a valid raw MP4 with Content-Type video/mp4 within request limits. No provider is bundled and no fake generation is returned. Review generated media rights.
- **Tesseract OCR:** included in the base worker image; samples frames approximately once per second.
- **Conventional upscaling and FPS interpolation:** FFmpeg Lanczos and motion interpolation, **not** deep neural restoration. 4K/8K and high FPS can be slow or impractical on CPU.

Optional requirements may conflict across model ecosystems. Use separate worker images for large models if needed. No GPU entitlement or paid API included. The optional integrations have not been validated against real weights or credentials in this environment.

## 5. Tests

```bash
cd backend && npm ci && npm test
cd ../frontend && npm ci && npm run build
cd ..
python -m pip install -r ai-service/requirements.txt
python -m unittest discover -s tests -v
```

For a live running stack: `python tests/smoke_e2e.py`. To run the browser smoke test, install Playwright with `pip install playwright` and `python -m playwright install chromium`, then run `python tests/smoke_browser.py`. Set SMOKE_URL and SMOKE_ORIGIN to match your deployment. The smoke tests create test accounts; run against a disposable database.

CI runs the API parameter validation tests, frontend production build, media engine fixture tests and Compose config syntax check. The fixture uses synthetic test video and a test tone, not copyrighted media.

## 6. Supported files and limits

Upload up to 250 MiB, maximum 2 hours; analysis of 4K or lower; reverse maximum 60 seconds. Browser playback depends on codec support (MP4 H.264/AAC recommended). FFmpeg processing is CPU-limited in default Compose. Output and reports can be deleted in the UI. Job history and media list are currently capped at the latest 100 entries. Audio-only files are not accepted as primary media. Basic text overlays, grayscale/motion filters and crop settings are parameter-based, not a multi-track NLE.

Before deployment read docs/DEPLOYMENT.md and docs/FEATURES.md. Review docs/TEST-REPORT.md for actual test outcomes.

## 7. Source directories

- frontend: responsive React UI, CSS, Vite and reverse proxy.
- backend: Express API, auth, MongoDB persistence and queue.
- ai-service: FastAPI worker, FFmpeg/OpenCV algorithms and AI adapters.
- shared: single capability and parameter catalog.
- tests: executable synthetic media tests.
- docs: API, feature matrix, deployment and test report.
- .github/workflows: CI checks.

This is an original design and not a clone of any proprietary editor.
#   V i s i o n S t u d i o - A I  
 