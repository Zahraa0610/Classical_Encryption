import { useEffect, useRef, useState, type FormEvent } from "react";
import { cancelSignup, continueAsGuest, logIn, logOut, resendCode, signUp, verifyEmail } from "./api";
import type { AuthError, Me, PendingSignup } from "./types";

type Tab = "login" | "signup" | "verify";
type Result = Me | PendingSignup | AuthError;

// Header user menu: guest by default, with log in / sign up (+ emailed code) / log out.
export default function UserMenu({ me, onChange }: { me: Me | null; onChange: (me: Me) => void }) {
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState<Tab>("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [pendingEmail, setPendingEmail] = useState("");
  const [resendIn, setResendIn] = useState(0);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const d = dialog.current;
    if (!d) return;
    if (open && !d.open) d.showModal?.();
    if (!open && d.open) d.close();
  }, [open]);

  // Remember a sign-up that is still waiting for its code (e.g. after a page reload).
  useEffect(() => { if (me?.pendingEmail) setPendingEmail(me.pendingEmail); }, [me?.pendingEmail]);

  // Countdown for the "Send a new code" button.
  useEffect(() => {
    if (resendIn <= 0) return;
    const t = setTimeout(() => setResendIn(s => s - 1), 1000);
    return () => clearTimeout(t);
  }, [resendIn]);

  function switchTab(which: Tab) { setTab(which); setError(""); setNotice(""); }
  function show(which: "login" | "signup") {
    switchTab(which === "signup" && pendingEmail ? "verify" : which);
    setPassword(""); setOpen(true);
  }
  function toVerify(address: string, wait = 0, message = "") {
    setPendingEmail(address); setCode(""); setResendIn(wait); setPassword("");
    setTab("verify"); setNotice(message);
  }

  // Other parts of the shell (e.g. the sidebar account card) can open this dialog.
  // A ref keeps the listener calling the latest show(), which knows about a pending sign-up.
  const showRef = useRef(show);
  showRef.current = show;
  useEffect(() => {
    const onOpen = (e: Event) => showRef.current((e as CustomEvent).detail === "login" ? "login" : "signup");
    window.addEventListener("cipherlab:auth", onOpen);
    return () => window.removeEventListener("cipherlab:auth", onOpen);
  }, []);

  async function act(fn: () => Promise<Result>) {
    setBusy(true); setError(""); setNotice("");
    try {
      const res = await fn();
      if (!res.ok) {
        if (res.needsVerification && res.email) toVerify(res.email, res.resendIn ?? 0);
        if (res.retryIn) setResendIn(res.retryIn);
        setError(res.error);
        return;
      }
      if ("pending" in res) { toVerify(res.email, res.resendIn, `We sent a 6-digit code to ${res.email}.`); return; }
      setPendingEmail(""); setCode("");
      onChange(res); setOpen(false); setPassword("");
    } catch { setError("Could not reach the server. Check that Flask is running."); }
    finally { setBusy(false); }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    if (tab === "verify") act(() => verifyEmail(code));
    else act(() => tab === "login" ? logIn(email, password) : signUp(name, email, password));
  }

  async function differentEmail() {
    setBusy(true);
    try { onChange(await cancelSignup()); } catch { /* the server forgets it after a day anyway */ }
    finally { setBusy(false); }
    setPendingEmail(""); setCode(""); setResendIn(0); switchTab("signup");
  }

  const user = me?.user;
  const verifying = tab === "verify";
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
        <div className="panel-heading"><h2 id="auth-title">{verifying ? "Verify your email" : tab === "login" ? "Log in" : "Create an account"}</h2><button type="button" onClick={() => setOpen(false)} aria-label="Close">×</button></div>
        {verifying ? <>
          <p className="muted small">Enter the 6-digit code we emailed to <strong>{pendingEmail}</strong>. It expires in 15 minutes. Check your spam folder if you can't see it.</p>
          <label>Verification code<input value={code} onChange={e => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))} required inputMode="numeric" pattern="\d{6}" maxLength={6} autoComplete="one-time-code" autoFocus placeholder="123456" /></label>
        </> : <>
          <div className="segmented" role="group" aria-label="Account action">
            <button type="button" aria-pressed={tab === "login"} onClick={() => switchTab("login")}>Log in</button>
            <button type="button" aria-pressed={tab === "signup"} onClick={() => switchTab("signup")}>Sign up</button>
          </div>
          {tab === "signup" && <label>Name<input value={name} onChange={e => setName(e.target.value)} required maxLength={60} autoComplete="name" /></label>}
          <label>{tab === "signup" ? "AUB email" : "Email"}<input type="email" value={email} onChange={e => setEmail(e.target.value)} required maxLength={120} autoComplete="email" placeholder={tab === "signup" ? "you@mail.aub.edu" : undefined} /></label>
          <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} required minLength={tab === "signup" ? 8 : 1} autoComplete={tab === "login" ? "current-password" : "new-password"} /></label>
          {tab === "signup" && <p className="muted small">Use your @mail.aub.edu address and a password of at least 8 characters. We'll email you a code to confirm the address. Your guest results move into the new account.</p>}
        </>}
        {notice && <p className="muted small" role="status">{notice}</p>}
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" disabled={busy || (verifying && code.length !== 6)}>{busy ? "Please wait…" : verifying ? "Verify and create account" : tab === "login" ? "Log in" : "Send code"}</button>
        {verifying ? <>
          <button type="button" onClick={() => act(resendCode)} disabled={busy || resendIn > 0}>{resendIn > 0 ? `Send a new code (${resendIn} s)` : "Send a new code"}</button>
          <button type="button" className="link-button" onClick={differentEmail} disabled={busy}>Use a different email</button>
        </> : pendingEmail && tab === "signup" ? <button type="button" className="link-button" onClick={() => switchTab("verify")}>I have a code for {pendingEmail}</button> : null}
        <button type="button" onClick={() => act(continueAsGuest)} disabled={busy}>Continue as guest</button>
      </form>
    </dialog>
  </div>;
}
