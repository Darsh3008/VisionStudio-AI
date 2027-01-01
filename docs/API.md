# API reference

All browser calls are same-origin. Mutating /api requests require Origin matching APP_ORIGIN. Auth uses the HttpOnly SameSite=Strict session cookie. Responses are JSON except protected media routes.

| Method | Route | Purpose |
|---|---|---|
| POST | /api/auth/register | {email,password} |
| POST | /api/auth/login | {email,password} |
| GET | /api/auth/me | Account |
| POST | /api/auth/logout | Clear cookie |
| GET | /api/tools | Tool registry, availability and parameter schemas |
| POST | /api/videos | multipart field video; validated through worker |
| GET | /api/videos | Latest user uploads |
| GET | /api/videos/:id/media | Stream owned source, range supported |
| DELETE | /api/videos/:id | Delete owned source when not in active use |
| POST | /api/jobs | {tool, videoId, params}; optional second video in params.second |
| GET | /api/jobs | Latest user jobs |
| POST | /api/jobs/:id/cancel | Request cancellation |
| GET | /api/jobs/:id/output | Completed output |
| GET | /api/jobs/:id/report | Completed JSON report |
| DELETE | /api/jobs/:id | Remove terminal job and outputs |
| GET | /health | API health |
 
Job states: queued, running, completed, failed, cancelled. Progress comes from frames, actual encoded timestamps or completed stages, capped at 99 until completion. Pending provider jobs have an indeterminate stage rather than invented percentages. Retry by submitting the original job parameters again.

Private worker FastAPI: /health, /capabilities, /probe (requires worker secret), /docs (Swagger). Private Express routes /internal/claim and /internal/:id/update require worker secret; these are not exposed by Nginx. The Express API uses this reference rather than a generated Swagger contract.
