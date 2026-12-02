# Deployment

The supported capstone deployment is one Render Free Docker Web Service. See `submission/GITHUB_AND_RENDER_STEPS.md` for the exact UI sequence.

Root files required: `Dockerfile`, `render.yaml`, `deploy/nginx.conf.template`, `deploy/supervisord.conf`, `deploy/start.py`.

The container build compiles Next.js to static production assets (without a Node runtime process), installs the Python backend and Streamlit dependencies, and starts FastAPI, Streamlit and Nginx. `PORT` is validated at boot; Nginx binds to that port. The Render health check is `/backend/readyz`.

## Required environment

| Variable | Value / purpose |
|---|---|
| `PORT` | Injected by Render; default expected port is 10000 |
| `SIGNAL_ENV` | `production` |
| `SIGNAL_DATABASE_URL` | `sqlite:////app/var/signal.db` |
| `SIGNAL_ALLOWED_ORIGINS` | Exact deployed HTTPS origin |
| `SIGNAL_TRUST_PROXY` | `true` behind Render/Nginx reverse proxy |
| `SIGNAL_ROOT_PATH` | `/backend` for correct FastAPI docs/OpenAPI URLs behind the path prefix |
| `SIGNAL_API_URL` | `http://127.0.0.1:8000` for Streamlit |
| `BACKEND_URL` | `http://127.0.0.1:8000` for Next.js rewrites |
| `NEXT_PUBLIC_DASHBOARD_URL` | `/dashboard/` |
| `GROQ_API_KEY` | Optional secret; not required |

## Free-tier limitations

Render Free web services currently provide 512 MB RAM, spin down after 15 minutes idle and wake on request. Its local file system is ephemeral, so SQLite is not durable. Render free web services cannot attach persistent disks. This configuration is intentionally a demo/capstone deployment, not a durable production deployment. See https://render.com/docs/free.

Render documentation also recommends isolating multiple apps into different services for production. The single-container arrangement is a capstone-only compromise under a 512 MB free instance and may be constrained by RAM or cold starts. This project intentionally combines the processes only to satisfy the one-public-platform demonstration request.
