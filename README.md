# CipherLab

CipherLab is an interactive educational web platform for learning classical encryption and hash collision security. Instead of only returning ciphertext, CipherLab walks through every step of each calculation, lets students pin and compare steps side by side, inspect internal matrices and variables, practise predicting steps, and take timed speed tests.

## Install & Run

**Quick start (macOS / Linux):** `bash start.sh` from this folder starts both servers (it creates `backend/.venv` and runs `npm install` only if needed). Then open `http://localhost:5173`.

Or run the two terminals by hand:

Run two terminals side by side (Python 3.11+ and Node.js 18+):

### Terminal 1 — Backend (Flask, port 5000)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
flask --app app run --debug     # http://127.0.0.1:5000
```

### Terminal 2 — Frontend (Vite + React, port 5173)

```powershell
cd frontend
npm install                     # if dependencies are needed
npm run dev                     # http://localhost:5173
```

Open `http://localhost:5173` in your browser. Vite proxies all `/api` requests to Flask on port `5000`.
*(Tip: to let classmates on the same Wi-Fi join a live `/teach` room on your laptop, start Vite with `npm run dev -- --host`.)*

## Run the Tests & Typecheck

Backend unit & integration tests (`pytest`):

```powershell
cd backend
pytest
```

Frontend TypeScript check & production build:

```powershell
cd frontend
npm run build
```

## Platform Features

- **Ciphers (`/cipher/<id>`):** Caesar, Mono-alphabetic, Affine (with two-letter frequency crack), Vigenère, Playfair (5×5 matrix), and Hill (2×2 & 3×3 matrices with modular inverse).
- **CipherWorkbench:** Inline key validation, live key details preview, `.txt` file load & save, copy output, and one-click "Decrypt/Encrypt this result" round-trip check.
- **StepViewer & Debugger:** Previous / Next, Play / Pause with `0.5x`–`4x` speed control, scrubber slider, **Pin step** side tray with side-by-side step comparison, **Run to pinned step** (breakpoint mode), and a formatted **Debug inspector** (key/value rows and 2D matrix grids).
- **Training (`/practice`, `/speedtest`, `/dashboard`):** Step-by-step prediction quizzes with hints and missed-step review, timed multi-cipher mock tests, and per-cipher accuracy/speed analytics with a "Practise this next" recommendation.
- **Accounts, Guest Mode & Theme:** Sign up, log in, log out, and **Continue as guest** backed by SQLite (`backend/instance/cipherlab.sqlite3`) and `werkzeug.security` password hashing. Every visitor starts as an isolated session guest by default, and light/dark theme preferences are remembered per user.
  - **Email verification:** Sign up is limited to `@mail.aub.edu` addresses and emails a 6-digit code (valid 15 min, 5 tries, one resend per minute). The details wait in a `pending_signups` table and the account is only created once the code is entered, so fake addresses never become users; unconfirmed sign-ups are deleted after 24 h.
  - **Sending real email:** fill in `backend/instance/mail.env` (see "Mail verification" below) or set `CIPHERLAB_SMTP_HOST`, `CIPHERLAB_SMTP_PORT` (587 STARTTLS / 465 SSL), `CIPHERLAB_SMTP_USER`, `CIPHERLAB_SMTP_PASSWORD` and optionally `CIPHERLAB_SMTP_FROM` before starting Flask (e.g. Gmail: `smtp.gmail.com`, port 587, with an [App Password](https://myaccount.google.com/apppasswords)). Without them, the code is printed in the Flask terminal so local development works offline.
- **Tools & Labs:**
  - **Extended Euclid (`/euclid`):** Step-by-step modular inverse calculator using `extended_gcd` rendered in `StepViewer` (`POST /api/tools/euclid` with `{a, m}`, plus `/api/tools/euclid/inverse` with `{a, modulus}`).
  - **Birthday Attack Lab (`/birthday`):** Birthday paradox probability calculator and live bounded collision search over truncated SHA-256 fingerprints (`4`–`24` bits, `POST /api/labs/birthday/attack`).
  - **Classroom Rooms (`/play`, `/teach`):** Live classroom competitions, 1v1 duels, and printable assignments.

## How to Add a Cipher (No Shared Files to Edit)

Everything is auto-discovered from its folder so team branches merge cleanly without conflicts:

1. **Backend module:** Create `backend/ciphers/<id>.py`, subclass `CipherModule` from `core.types`, implement `validate_key`, `random_key`, `details`, `encrypt`, and `decrypt`, and end the file with:
   ```python
   module = MyCipher()
   ```
   *(Optional: attach a Flask `Blueprint` to `blueprint` on your class or module for custom endpoints like `/crack`.)*
2. **Backend tests:** Create `backend/tests/test_<id>.py` and run `pytest`.
3. **Frontend UI:** Create `frontend/src/ciphers/<id>/index.tsx` default-exporting a `CipherUI` object (`{ id, defaultKey, KeyInput, Details?, extraTabs? }`). Until a custom UI exists, the workbench automatically falls back to a JSON/text key input.

Use `backend/ciphers/caesar.py` and `frontend/src/ciphers/caesar/` as a minimal template.

## How to Add a Page (Mode, Lab, Tool, or Page)

1. **Frontend page:** Create `frontend/src/{modes|labs|tools|pages}/<name>/index.tsx` default-exporting a `PageEntry`:
   ```tsx
   const page: PageEntry = { path: "/my-page", label: "My Page", Component: MyPage, order: 60 };
   export default page;
   ```
   It is automatically registered in React Router, the sidebar navigation, and the home overview cards.
2. **Backend endpoints (optional):** Create `backend/labs/<name>.py` or `backend/tools/<name>.py` and define a Flask `blueprint` variable; `backend/core/registry.py` registers it automatically at startup.


## Mail verification
Only AUB student addresses can sign up: the email must end in `@mail.aub.edu` (checked in `backend/core/auth.py`, `ALLOWED_EMAIL_DOMAIN`). Upon signing up, the user is emailed a 6-digit code and the account is only created once they enter it. Sending is handled by `backend/core/mailer.py` and `backend/core/auth.py`.

To send real emails, copy `backend/mail.env.example` to `backend/instance/mail.env` and fill in the Gmail address and its App Password, then restart the backend. `backend/instance/` is git-ignored, so the password never goes to GitHub. On startup the backend prints whether email is on. Check the setup with:

```bash
cd backend && .venv/bin/python -m flask --app app send-test-email you@mail.aub.edu
```

Until the file is filled in, the code is printed in the Flask terminal instead. Environment variables with the same names (`CIPHERLAB_SMTP_HOST`, `_PORT`, `_USER`, `_PASSWORD`, `_FROM`) override the file, for example `export CIPHERLAB_SMTP_USER=...` on macOS/Linux or `$env:CIPHERLAB_SMTP_USER="..."` in PowerShell.

The password is a Google **App Password**, created at https://myaccount.google.com/apppasswords (the account needs 2-step verification turned on). It is not the normal Gmail password. Never write it into a file that is committed.
