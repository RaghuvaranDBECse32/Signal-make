# GitHub update and Render Free deployment

## A. Preserve the existing Git history

The uploaded ZIP is a source archive; it does not include `.git` metadata. Do not replace your whole local repository with a fresh `git init` if you want to preserve commits. Clone or open the same repository already linked to the HiDevs capstone, create a branch, then copy the extracted project contents into that checkout.

```powershell
# Example: use the repository URL already attached to your HiDevs submission.
git clone https://github.com/RaghuvaranDBECse32/feedback-intelligence-system.git
cd feedback-intelligence-system
git checkout -b signal-2.0-render-submission
```

Copy the extracted ZIP contents into the repository root (including hidden `.github` files), then:

```powershell
git status
git add -A
git diff --cached --stat
git commit -m "feat: consolidate Signal 2.0 hybrid feedback platform"
git push -u origin signal-2.0-render-submission
```

Open a Pull Request or merge the branch into the branch configured in HiDevs after reviewing the diff. Do not commit `.env`, API keys, private data, local databases, screenshots containing credentials, or `node_modules`.

If the portal is specifically bound to a different existing repository, update that repository instead; do not create a second submission repository unless the portal requires it. The prior evaluator reviewed `feedback-intelligence-system`, while the original capstone specification requested Python/Streamlit. This unified version retains a full Streamlit Python dashboard and adds Next.js as an additional client. Confirm the correct repository/stack is attached to the resubmission entry.

## B. Deploy the single Docker service on Render

1. Push the branch to GitHub.
2. Open https://dashboard.render.com/ and connect GitHub if needed.
3. Select **New → Blueprint** and select the repository/branch containing this root `render.yaml`.
4. Check the service summary: `signal-2-0`, Docker, Free plan, root context `.`. Do not choose a paid instance, persistent disk or paid database.
5. Deploy. Watch the build and runtime logs. The Docker build exports Next.js as static assets (no Node server is kept running), then starts FastAPI, Streamlit and Nginx behind the injected Render port.
6. If Render assigns a different service name/domain, set the following environment values to the actual URL, then redeploy:
   - `SIGNAL_ALLOWED_ORIGINS=https://YOUR-SERVICE.onrender.com`
   - `SIGNAL_WEB_URL=https://YOUR-SERVICE.onrender.com`
   - `NEXT_PUBLIC_DASHBOARD_URL=/dashboard/` (same-origin path)
7. Optional: add `GROQ_API_KEY` as a secret. It is not required for the project to run.

## C. Verify the live service

Replace `YOUR-SERVICE` with the actual Render URL:

- `https://YOUR-SERVICE.onrender.com/`
- `https://YOUR-SERVICE.onrender.com/dashboard/`
- `https://YOUR-SERVICE.onrender.com/backend/docs`
- `https://YOUR-SERVICE.onrender.com/backend/healthz`
- `https://YOUR-SERVICE.onrender.com/backend/readyz`

Then run the synthetic demo, upload a CSV, generate PDF/CSV downloads, verify the Streamlit dashboard and inspect Render logs. Record the actual URL, deploy commit, date and results in `VALIDATION_STATUS.md`.

## Free-tier warning

Render Free sleeps after 15 minutes without inbound traffic and may take about a minute to wake. Its filesystem is ephemeral; SQLite datasets can be lost after spin-down, restart or redeploy. Export what you need. Do not upload confidential feedback. Render's documentation says the Free plan does not support persistent disks and recommends against combining multiple apps in one service for production; this single-service arrangement is a capstone demo compromise, not the preferred scaled architecture.
