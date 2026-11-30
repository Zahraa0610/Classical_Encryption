# CipherLab: free Render demonstration

This folder deploys the existing Flask API and compiled React frontend together.
The cipher modules and shared app files do not need to change. Local development
still uses Flask and Vite in separate terminals.

## 1. Add these files on a deployment branch

In GitHub Desktop, switch to main, Fetch/Pull, and create `deployment/render`.
Apply the supplied patch from a terminal at the repository root:

```powershell
git apply --check "C:\Users\hragt\Documents\Codex\2026-11-22\new-chat\outputs\render_deployment.patch"
git apply "C:\Users\hragt\Documents\Codex\2026-11-22\new-chat\outputs\render_deployment.patch"
```

Alternatively, extract the ZIP's `deployment` folder into the repository root.
Use either the patch or ZIP, once. Review the six new files in GitHub Desktop,
commit with `Add Render deployment for CipherLab`, then Publish branch.
No merge into main is needed to try hosting this branch.

## 2. Create a Render Web Service

Sign in at https://dashboard.render.com/ and connect GitHub. The repository owner
may need to approve access. Select New > Web Service and choose this repository.

| Setting | Value |
| --- | --- |
| Name | Any available name, for example `cipherlab-demo` |
| Branch | `deployment/render` (or the branch containing these files) |
| Language / Runtime | Docker |
| Region | Frankfurt if available |
| Root Directory | Leave empty: the build needs both backend and frontend |
| Dockerfile Path | `deployment/Dockerfile` |
| Docker Build Context Directory, if shown | `.` (repository root) |
| Docker Command | Leave empty; the Dockerfile supplies it |
| Instance Type | Free |
| Health Check Path | `/healthz` |
| Auto-Deploy | Off for the initial demo; deploy approved updates manually |

Docker builds React on Render, so you do not have to install Docker on your laptop,
upload node_modules, or run build/start commands in the dashboard.

Under Environment Variables, add **CIPHERLAB_SECRET**. Use Render's Generate
option if offered, or generate a value locally with this command from the
repository root:

```powershell
.\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Paste the result only into the hosting secret setting. Keep the same value on
later deployments. Do not commit it. The production app refuses to start if it
is missing or shorter than 32 characters. No database URL is needed.

The production entry point also configures the separate classroom/duel database
(`ROOMS_DB`) beside the accounts database, in a writable directory. In this
container that is `/tmp/cipherlab/rooms.sqlite3`. To choose another location,
set `CIPHERLAB_ROOMS_DB`; its parent directory is created at startup.

Click Deploy Web Service. Once it is Live, open its HTTPS `onrender.com` URL.

## 3. Check the public website

Open the URL from a phone on mobile data or another computer. Check:

- Overview lists all six ciphers; encryption, decryption, and steps work.
- Hill 2x2 key `[[3,3],[2,5]]`: HELP encrypts to HIAT and decrypts back.
- Hill 3x3 shortcut GYBNQKURP: ACT encrypts to POH and decrypts back.
- Refresh directly on `/cipher/hill`, `/birthday`, and `/dashboard`.
- Birthday probability for 23 people is about 50.73%; run a collision search.
- Sign up with a test account, sign out, log in, and save a practice result.
- If presenting classroom rooms, test joining from two devices.

## 4. Local verification (optional)

From the repository root, build the frontend, then run the deployment tests:

```powershell
Push-Location frontend
npm run build
Pop-Location
.\backend\.venv\Scripts\python.exe -m pytest deployment/test_wsgi.py -q
Push-Location backend
.\.venv\Scripts\python.exe -m pytest -q
Pop-Location
```

If Docker is already installed, you can also test the exact container:

```powershell
docker build -f deployment/Dockerfile -t cipherlab-demo .
$env:CIPHERLAB_SECRET = (& .\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
docker run --rm -p 10000:10000 -e CIPHERLAB_SECRET cipherlab-demo
```

Open http://localhost:10000 for ciphers and pages. Login cookies require HTTPS
in this production configuration; test login on Render's HTTPS address. The
automated tests exercise HTTPS session behavior without a public deployment.

## Free-plan behavior and existing issue

Render's free service sleeps after 15 minutes without inbound traffic and can
take about a minute to wake. Open the website shortly before presenting.

The container starts with a clean, temporary SQLite database, separate from the
database on your laptop. The Docker build excludes local databases, secret files,
virtual environments, and node_modules. Accounts and scores created online are
lost when the service sleeps, restarts, or redeploys. Classroom rooms, duels,
chat, and assignments use a separate SQLite file in that temporary directory
and are also lost when Render discards the container's filesystem. A process
restart alone keeps them if the database file is still present. This setup is
for a short demonstration.

The previously recorded Playfair trace-limit failure is independent of deployment;
check the latest backend test results before claiming that every test passes.
No deployment files change Playfair or suppress its test.

References: https://render.com/docs/docker,
https://render.com/docs/web-services, https://render.com/docs/free.
