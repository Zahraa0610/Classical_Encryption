import { useEffect, useRef, useState, type FormEvent } from "react";
import { continueAsGuest, logIn, logOut, signUp } from "./api";
import type { Me } from "./types";

// Header user menu: guest by default, with log in / sign up / log out.
export default function UserMenu({ me, onChange }: { me: Me | null; onChange: (me: Me) => void }) {
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState<"login" | "signup">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const d = dialog.current;
    if (!d) return;
    if (open && !d.open) d.showModal?.();
    if (!open && d.open) d.close();
  }, [open]);

  function show(which: "login" | "signup") { setTab(which); setError(""); setPassword(""); setOpen(true); }

  // Other parts of the shell (e.g. the sidebar account card) can open this dialog.
  useEffect(() => {
    const onOpen = (e: Event) => show((e as CustomEvent).detail === "login" ? "login" : "signup");
    window.addEventListener("cipherlab:auth", onOpen);
    return () => window.removeEventListener("cipherlab:auth", onOpen);
  }, []);

  async function act(fn: () => Promise<Me | { ok: false; error: string }>) {
    setBusy(true); setError("");
    try {
      const res = await fn();
      if (!res.ok) { setError(res.error); return; }
      onChange(res); setOpen(false); setPassword("");
    } catch { setError("Could not reach the server. Check that Flask is running."); }
    finally { setBusy(false); }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    act(() => tab === "login" ? logIn(email, password) : signUp(name, email, password));
  }

  const user = me?.user;
  return <div className="user-menu">
    {user ? <>
      <span className="user-chip" title={user.email}><span className="avatar" aria-hidden="true">{user.name.slice(0, 1).toUpperCase()}</span>{user.name}</span>
      <button onClick={() => act(logOut)} disabled={busy}>Log out</button>
    </> : <>
      <button onClick={() => show("login")}>Log in</button>
      <button className="primary" onClick={() => show("signup")}>Sign up</button>
    </>}
    <dialog ref={dialog} className="auth-dialog" onClose={() => setOpen(false)} aria-labelledby="auth-title">
      <form onSubmit={submit} className="auth-form">
        <div className="panel-heading"><h2 id="auth-title">{tab === "login" ? "Log in" : "Create an account"}</h2><button type="button" onClick={() => setOpen(false)} aria-label="Close">×</button></div>
        <div className="segmented" role="group" aria-label="Account action">
          <button type="button" aria-pressed={tab === "login"} onClick={() => { setTab("login"); setError(""); }}>Log in</button>
          <button type="button" aria-pressed={tab === "signup"} onClick={() => { setTab("signup"); setError(""); }}>Sign up</button>
        </div>
        {tab === "signup" && <label>Name<input value={name} onChange={e => setName(e.target.value)} required maxLength={60} autoComplete="name" /></label>}
        <label>{tab === "signup" ? "AUB email" : "Email"}<input type="email" value={email} onChange={e => setEmail(e.target.value)} required maxLength={120} autoComplete="email" placeholder={tab === "signup" ? "you@mail.aub.edu" : undefined} /></label>
        <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} required minLength={tab === "signup" ? 8 : 1} autoComplete={tab === "login" ? "current-password" : "new-password"} /></label>
        {tab === "signup" && <p className="muted small">Use your @mail.aub.edu address and a password of at least 8 characters. Your guest results move into the new account.</p>}
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" disabled={busy}>{busy ? "Please wait…" : tab === "login" ? "Log in" : "Create account"}</button>
        <button type="button" onClick={() => act(continueAsGuest)} disabled={busy}>Continue as guest</button>
      </form>
    </dialog>
  </div>;
}
