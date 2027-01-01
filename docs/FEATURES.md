# Feature coverage

100 tool entries: 33 conventional implemented paths, 13 optional integration paths, 54 planned. ‘Implemented’ identifies source code, not a guarantee of verified runtime. The capability check disables missing model/provider prerequisites. See TEST-REPORT.md for executed tests.

## Editor

| Tool | Engine | Status |
|---|---|---|
| Trim video | FFmpeg | Implemented |
| Split / extract segment | FFmpeg | Implemented |
| Merge videos | FFmpeg | Implemented |
| Crop video | FFmpeg | Implemented |
| Resize / aspect ratio | FFmpeg | Implemented |
| Rotate | FFmpeg | Implemented |
| Flip | FFmpeg | Implemented |
| Compress | FFmpeg | Implemented |
| Convert format | FFmpeg | Implemented |
| Speed control | FFmpeg | Implemented |
| Reverse | FFmpeg | Implemented — Limited to 60 seconds to control memory. |
| Freeze last frame | FFmpeg | Implemented |
| Loop video | FFmpeg | Implemented |
| Extract frame | FFmpeg | Implemented |
| Fade transition | FFmpeg | Implemented |
| Color correction / grading | FFmpeg | Implemented |
| Text overlay / watermark | FFmpeg | Implemented |
| Privacy blur region | FFmpeg | Implemented |
| Picture-in-picture / composite | FFmpeg | Implemented |
| Multi-track timeline | Planned | Planned; not implemented — Not implemented in this release. |
| Undo / redo clip editing | Planned | Planned; not implemented — Not implemented in this release. |
| Batch processing | Planned | Planned; not implemented — Not implemented in this release. |

## Enhance

| Tool | Engine | Status |
|---|---|---|
| Resolution upscale | FFmpeg | Implemented — Lanczos scaling, not AI-generated detail. |
| Sharpen / mild deblur | FFmpeg | Implemented |
| Denoise / artifact reduction | FFmpeg | Implemented |
| Low-light enhancement | FFmpeg | Implemented |
| Interpolate frames | FFmpeg | Implemented — Motion-compensated interpolation, not RIFE. |
| Stabilize video | FFmpeg | Implemented |
| Reduce flicker | FFmpeg | Implemented |
| AI super-resolution | Real-ESRGAN | Conditional / experimental — Requires configured Real-ESRGAN executable and model files. |
| AI deblurring (Restormer) | Planned | Planned; not implemented — Not implemented in this release. |
| AI denoising (FastDVDnet) | Planned | Planned; not implemented — Not implemented in this release. |
| AI colorization (DeOldify) | Planned | Planned; not implemented — Not implemented in this release. |
| RIFE frame interpolation | Planned | Planned; not implemented — Not implemented in this release. |
| HDR restoration | Planned | Planned; not implemented — Not implemented in this release. |
| Face restoration | Planned | Planned; not implemented — Not implemented in this release. |
| Scratch removal | Planned | Planned; not implemented — Not implemented in this release. |

## Detect

| Tool | Engine | Status |
|---|---|---|
| Motion detection | OpenCV | Conditional / experimental — Requires opencv-python-headless. |
| Face detection | OpenCV | Conditional / experimental — Haar cascade; no identity recognition. |
| Object / person / vehicle / animal detection | YOLO | Conditional / experimental — Requires Ultralytics and local YOLO weights. |
| LipTrace · speaking activity | MediaPipe | Conditional / experimental — Face landmarks; movement is not confirmed speech. |
| Human pose estimation | MediaPipe | Conditional / experimental |
| Hand landmarks | MediaPipe | Conditional / experimental |
| Text detection / OCR | Tesseract | Conditional / experimental |
| Scene change detection | FFmpeg | Implemented |
| Consent-based face recognition | Planned | Planned; not implemented — Not implemented in this release. |
| Visual speech recognition | Planned | Planned; not implemented — Not implemented in this release. |
| Eye blink detection | Planned | Planned; not implemented — Not implemented in this release. |
| Gaze estimation | Planned | Planned; not implemented — Not implemented in this release. |
| Facial expression classification | Planned | Planned; not implemented — Not implemented in this release. |
| Gesture recognition | Planned | Planned; not implemented — Not implemented in this release. |
| Body / object segmentation (SAM 2) | Planned | Planned; not implemented — Not implemented in this release. |
| Number plate OCR | Planned | Planned; not implemented — Not implemented in this release. |
| Action recognition | Planned | Planned; not implemented — Not implemented in this release. |
| Fall detection | Planned | Planned; not implemented — Not implemented in this release. |
| Deepfake detection | Planned | Planned; not implemented — Not implemented in this release. |
| Anomaly detection | Planned | Planned; not implemented — Not implemented in this release. |
| Depth estimation | Planned | Planned; not implemented — Not implemented in this release. |

## Track

| Tool | Engine | Status |
|---|---|---|
| Multi-object tracking / counting | YOLO + ByteTrack | Conditional / experimental |
| Optical flow visualization | OpenCV | Conditional / experimental |
| Single-object tracking | Planned | Planned; not implemented — Not implemented in this release. |
| Face / body / hand tracking | Planned | Planned; not implemented — Not implemented in this release. |
| Tracking trajectories | Planned | Planned; not implemented — Not implemented in this release. |
| Automatic object-following crop | Planned | Planned; not implemented — Not implemented in this release. |

## Audio

| Tool | Engine | Status |
|---|---|---|
| Extract audio | FFmpeg | Implemented |
| Trim audio | FFmpeg | Implemented |
| Audio noise reduction | FFmpeg | Implemented |
| Normalize audio volume | FFmpeg | Implemented |
| Detect silence | FFmpeg | Implemented |
| Speech-to-text / subtitles | faster-whisper | Conditional / experimental — Requires local Whisper model and audio. |
| Audio replacement / merging | Planned | Planned; not implemented — Not implemented in this release. |
| Vocal / music separation | Planned | Planned; not implemented — Not implemented in this release. |
| Subtitle translation | Planned | Planned; not implemented — Not implemented in this release. |
| Speaker diarization | Planned | Planned; not implemented — Not implemented in this release. |
| Silence removal | Planned | Planned; not implemented — Not implemented in this release. |
| Text-to-speech | Planned | Planned; not implemented — Not implemented in this release. |
| Audio-video sync | Planned | Planned; not implemented — Not implemented in this release. |

## Analyze

| Tool | Engine | Status |
|---|---|---|
| Video metadata / quality report | FFprobe | Implemented |
| Video Q&A / summary | Gemini | Conditional / experimental — Requires GEMINI_API_KEY and explicit consent. |
| Semantic video search | Planned | Planned; not implemented — Not implemented in this release. |
| Highlight extraction | Planned | Planned; not implemented — Not implemented in this release. |
| Chapter generation | Planned | Planned; not implemented — Not implemented in this release. |
| Content moderation | Planned | Planned; not implemented — Not implemented in this release. |
| Sports analysis | Planned | Planned; not implemented — Not implemented in this release. |
| Exercise posture feedback | Planned | Planned; not implemented — Not implemented in this release. |
| Event detection | Planned | Planned; not implemented — Not implemented in this release. |
| Automatic tagging | Planned | Planned; not implemented — Not implemented in this release. |

## Generate

| Tool | Engine | Status |
|---|---|---|
| Text-to-video | Configured provider | Conditional / experimental — Requires a compatible generation endpoint. |
| Image-to-video | Planned | Planned; not implemented — Not implemented in this release. |
| Video-to-video | Planned | Planned; not implemented — Not implemented in this release. |
| AI background removal / replacement | Planned | Planned; not implemented — Not implemented in this release. |
| Object removal / inpainting | Planned | Planned; not implemented — Not implemented in this release. |
| Outpainting | Planned | Planned; not implemented — Not implemented in this release. |
| Style transfer | Planned | Planned; not implemented — Not implemented in this release. |
| Lip sync | Planned | Planned; not implemented — Not implemented in this release. |
| Talking avatars | Planned | Planned; not implemented — Not implemented in this release. |
| Motion transfer | Planned | Planned; not implemented — Not implemented in this release. |
| AI animation | Planned | Planned; not implemented — Not implemented in this release. |
| 3D reconstruction | Planned | Planned; not implemented — Not implemented in this release. |
| Automatic reframing | Planned | Planned; not implemented — Not implemented in this release. |

## Platform scope

Implemented: account registration/login/logout, private uploads, media library, tool navigation/search, queue state, job cancellation/retry, progress polling, result preview, before/after side-by-side, JSON/CSV export, light/dark theme, settings, local volume and Compose.

Not implemented: project folders, multi-track timeline, advanced undo/redo, full admin dashboard, public API keys, Redis/Celery, WebSockets, S3, batch job UI, billing, password reset, full OpenAPI for Express, automatic GPU deployment, production monitoring.
