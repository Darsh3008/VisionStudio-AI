# Deployment hardening checklist

Docker Compose is intended for local development and a single-host MVP. It binds only frontend port 8080; internal MongoDB and worker ports are not published.

For AWS EC2 (Linux) install Docker Engine and Compose, clone or copy the source, set secure values in .env, then run docker compose up --build -d. Place an HTTPS reverse proxy/load balancer in front of port 8080, restrict inbound access to 443 and administrator SSH, set APP_ORIGIN to the exact public HTTPS origin and COOKIE_SECURE=true, and restart the services. Do not allow external access to MongoDB, API internals or the worker. Use firewall rules to restrict outbound processing where possible; only allow needed AI providers. Start with small media and monitor memory/disk consumption. CPU tasks may fit a modest instance; optional neural models often need dedicated GPU infrastructure. Use a compatible GPU image, driver and runtime after verifying the selected model.

Before public use:
- Add MongoDB authentication/TLS and restricted roles; the local Compose database uses network isolation, not credential auth.
- Add object storage, quotas, retention policy, backup/restore and encrypted volumes, monitoring and alerting.
- Add email verification/password recovery, session revocation, stronger distributed rate limits and abuse prevention.
- Review CSRF/origin checks, cookie handling, cross-account ownership, dependency vulnerabilities, ffmpeg decoder vulnerabilities, and race conditions.
- Put media jobs inside stricter per-job sandbox/container with network denied and resource limits; current child process isolation is not a complete security boundary.
- Add MIME/codec allowlist review, upload scanner, duration and dimension policy, disk admission control; prevent volume exhaustion.
- Run full Compose E2E tests on the target machine, load tests, cancellation tests, recovery tests, long-media tests, and model-specific quality tests.
- Add automated deployment only after CI and environment-specific secrets are configured. CI included here checks builds/tests; it does not deploy.
- Model weights have independent licenses. Check their commercial and redistribution terms before shipping. No AI model weights are packaged.
- Do not infer identity, emotion, speech content, or medical conclusions from uncertain video signals. Obtain appropriate consent for third-party media processing.

The project does not upload source to GitHub or deploy to an external server automatically. No production secrets or paid services are included.
