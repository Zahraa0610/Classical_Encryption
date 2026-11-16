# CipherLab - starter kit

A small working app that all four students build on. Nobody has to wait for anyone.

## Run it

Terminal 1 (backend, Python 3.11+):

    cd backend
    python -m venv .venv
    .venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
    pip install -r requirements.txt
    flask --app app run --debug     # http://127.0.0.1:5000
    pytest                          # run the tests

Terminal 2 (frontend, Node 18+):

    cd frontend
    npm install
    npm run dev                     # http://localhost:5173

Open http://localhost:5173 and try the "Caesar (demo)" cipher.

## What is already here

- backend/core/      contract types, text + math helpers, auto-discovery, generic cipher API
- backend/ciphers/caesar.py   finished demo cipher = the pattern to copy
- frontend/src/core/  types, api client, theme variables, basic StepViewer and CipherWorkbench
- frontend/src/ciphers/caesar/   the pattern for a cipher's key input and details panel

## Add a cipher (no shared file to edit)

1. Create backend/ciphers/<id>.py: subclass CipherModule, end the file with `module = MyCipher()`.
2. Create backend/tests/test_<id>.py.
3. Create frontend/src/ciphers/<id>/index.tsx that default-exports a CipherUI.
   (Until step 3 exists the cipher still works: the key is typed as JSON.)

## Add a page (Practice, Speed Test, Dashboard, a lab, a tool)

Create frontend/src/{modes|labs|tools|pages}/<name>/index.tsx that default-exports
`{ path: "/my-page", label: "My page", Component: MyPage }`. It appears in the sidebar.
For backend endpoints, define a Flask `blueprint` variable in backend/labs/<name>.py
or backend/tools/<name>.py; it is registered automatically.

## Git

One person: create the repo from this folder and push. Everyone: clone, create a branch,
merge small working pieces into main often. Each student only touches their own folders.
