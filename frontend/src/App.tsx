import { useEffect, useRef, useState } from "react";
import { NavLink, Route, Routes, useLocation, useParams } from "react-router-dom";
import { listAttempts, listCiphers } from "./core/api";
import CipherWorkbench from "./core/CipherWorkbench";
import { cipherUIs, pages } from "./core/discover";
import type { Attempt, CipherInfo } from "./core/types";

const cipherMeta: Record<string, { mark: string; category: string; level: string }> = {
  caesar: { mark: "↻", category: "Letter shift", level: "Beginner" },
  mono: { mark: "⇄", category: "Substitution", level: "Beginner" },
  affine: { mark: "ƒ", category: "Modular arithmetic", level: "Intermediate" },
  vigenere: { mark: "⌘", category: "Repeating keyword", level: "Intermediate" },
  playfair: { mark: "▦", category: "Letter pairs", level: "Advanced" },
  hill: { mark: "◈", category: "Matrix multiplication", level: "Advanced" },
};
const cipherOrder = ["caesar", "mono", "affine", "vigenere", "playfair", "hill"];
const cleanName = (name: string) => name.replace(" (demo)", "");
function CipherPage({ ciphers, status }: { ciphers: CipherInfo[]; status: string }) {
  const { id } = useParams();
  const cipher = ciphers.find(c => c.id === id);
  if (!cipher) return <div className="card"><h1>{status.startsWith("Loading") ? "Loading cipher" : "Cipher unavailable"}</h1><p className="muted">{status || "This cipher is not available. Choose one from the cipher library."}</p><NavLink to="/">Back to overview</NavLink></div>;
  return <CipherWorkbench key={cipher.id} cipher={cipher} ui={cipherUIs[cipher.id]} />;
}
function CipherWheel() {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  return <div className="wheel-scene" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="cipher-wheel">{alphabet.split("").map((letter, i) => <span key={letter} style={{ transform: `rotate(${i * 360 / 26}deg) translateY(-111px)` }}>{letter}</span>)}<div className="wheel-inner">{"DEFGHIJKLMNOPQRSTUVWXYZABC".split("").map((letter, i) => <span key={letter} style={{ transform: `rotate(${i * 360 / 26}deg) translateY(-78px)` }}>{letter}</span>)}</div><div className="wheel-core">C<span>SHIFT +3</span></div></div><div className="wheel-caption">SECRET IN. DISCOVERY OUT.</div></div>;
}
function Home({ ciphers, status, retry }: { ciphers: CipherInfo[]; status: string; retry: () => void }) {
  const [attempts, setAttempts] = useState<Attempt[] | null>(null);
  const [error, setError] = useState(false);
  const [query, setQuery] = useState("");
  useEffect(() => { listAttempts().then(a => { if (!Array.isArray(a)) throw new Error(); setAttempts(a); }).catch(() => setError(true)); }, []);
  const correct = (attempts ?? []).reduce((sum, a) => sum + a.correct, 0);
  const total = (attempts ?? []).reduce((sum, a) => sum + a.total, 0);
  const filtered = ciphers.filter(c => `${c.name} ${c.summary} ${cipherMeta[c.id]?.category ?? ""}`.toLowerCase().includes(query.toLowerCase().trim()));
  return <div className="overview">
    <section className="overview-intro"><div className="hero-copy"><div className="eyebrow">YOUR NEXT DISCOVERY AWAITS</div><h1>Crack the code.<br /><span>Become the cipher.</span></h1><p>Enter a world of secret messages. Explore classical encryption, follow every transformation, and put your codebreaking skills to the test.</p><div className="row"><NavLink className="button primary" to="/cipher/caesar">Start decoding</NavLink><NavLink className="button" to="/practice">Enter training</NavLink></div><div className="hero-tags"><span>{ciphers.length} classic ciphers</span><span>Interactive explanations</span><span>Learn by playing</span></div></div><CipherWheel /></section>
    <section className="stats-strip" aria-label="Learning progress"><div><span className="stat-icon" aria-hidden="true">◇</span><div><strong>{attempts ? Math.floor(correct / 10) + 1 : "—"}</strong><span>Codebreaker level</span></div></div><div><span className="stat-icon" aria-hidden="true">✧</span><div><strong>{attempts ? correct * 10 : "—"} <small>XP</small></strong><span>10 XP per correct answer</span></div></div><div><span className="stat-icon" aria-hidden="true">◎</span><div><strong>{attempts ? total : "—"}</strong><span>Questions answered</span></div></div><div><span className="stat-icon" aria-hidden="true">⌁</span><div><strong>{total ? `${Math.round(correct / total * 100)}%` : "—"}</strong><span>Answer accuracy</span></div></div></section>
    <div className="guide-callout"><p><strong>New to CipherLab?</strong> Your first encrypted message is only a few steps away.</p><NavLink to="/guide">Read the user guide</NavLink></div>
    <div className="library-layout"><section id="cipher-library"><div className="section-heading"><div><h2>Cipher library</h2><p className="muted">Start with Caesar, then explore more complex methods.</p></div><span className="pill">{ciphers.length} ciphers</span></div><label className="search-field"><span>Find a cipher</span><input type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="Search by name or method" /></label>
      {status && <div className="connection-notice" role="status"><strong>{status.startsWith("Loading") ? "Loading cipher library" : "Cipher library unavailable"}</strong><p>{status}</p><button onClick={retry}>Reload cipher list</button></div>}
      <div className="library-grid">{filtered.map(c => { const info = cipherMeta[c.id]; return <NavLink className={`library-card cipher-${c.id}`} key={c.id} to={`/cipher/${c.id}`}><div className="library-card-head"><span className="cipher-symbol">{info?.mark ?? "Cc"}</span><span className="difficulty">{info?.level ?? "Explore"}</span></div><h3>{cleanName(c.name)}</h3><span className="cipher-category">{info?.category ?? "Classical cipher"}</span><p>{c.summary}</p><span className="library-action">Open workbench</span></NavLink>; })}</div>{!status && filtered.length === 0 && <div className="card"><h3>No matching ciphers</h3><p className="muted">Try another name or clear your search to see the full library.</p><button onClick={() => setQuery("")}>Clear search</button></div>}</section>
      <aside className="overview-aside"><section className="card"><div className="eyebrow">YOUR CODEBREAKER PROFILE</div><div className="profile-emblem" aria-hidden="true">◇</div><h2>Keep your curiosity sharp.</h2>{error ? <p className="muted">Results are unavailable. Check the server connection and reload the page.</p> : attempts === null ? <p className="muted">Loading results…</p> : <><dl className="progress-list"><div><dt>Questions answered</dt><dd>{total}</dd></div><div><dt>Correct answers</dt><dd>{correct}</dd></div><div><dt>Accuracy</dt><dd>{total ? `${Math.round(correct / total * 100)}%` : "—"}</dd></div></dl><p className="muted">{total ? "Based on saved practice and speed-test results." : "Complete your first practice run to see your results here."}</p></>}<NavLink to="/dashboard">View full dashboard</NavLink><p className="session-note">Guest results are shared on this server and reset when it restarts.</p></section><NavLink className="speed-challenge" to="/speedtest"><span className="challenge-spark" aria-hidden="true">ϟ</span><div className="eyebrow">AGAINST THE CLOCK</div><h2>Quick mind.<br />Quicker decoder.</h2><p>Challenge yourself with a timed cipher test.</p><span className="button">Play speed test</span></NavLink><section className="card"><h2>Tools &amp; labs</h2><NavLink className="tool-link" to="/euclid"><strong>Extended Euclid</strong><span>Find modular inverses with a worked table.</span></NavLink><NavLink className="tool-link" to="/birthday"><strong>Birthday attack</strong><span>An extra lab about hash collisions.</span></NavLink></section><div className="help-note"><h3>Not sure where to begin?</h3><p>The user guide walks you through your first encrypted message in five minutes.</p><NavLink to="/guide">Read the user guide</NavLink></div></aside></div>
  </div>;
}
export default function App() {
  const [ciphers, setCiphers] = useState<CipherInfo[]>([]);
  const [status, setStatus] = useState("Loading available ciphers…");
  const [dark, setDark] = useState(() => localStorage.getItem("cipherlab-theme") !== "light");
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const mainRef = useRef<HTMLElement>(null);
  async function loadCiphers() {
    setStatus("Loading available ciphers…");
    try { const list = await listCiphers(); if (!Array.isArray(list)) throw new Error(); setCiphers([...list].sort((a, b) => { const ai = cipherOrder.indexOf(a.id), bi = cipherOrder.indexOf(b.id); return (ai < 0 ? 99 : ai) - (bi < 0 ? 99 : bi); })); setStatus(list.length ? "" : "No ciphers are registered on this server."); }
    catch { setStatus("Could not connect to the server. If you are running CipherLab locally, start the Flask backend and try again."); }
  }
  useEffect(() => { void loadCiphers(); }, []);
  useEffect(() => { document.documentElement.dataset.theme = dark ? "dark" : "light"; localStorage.setItem("cipherlab-theme", dark ? "dark" : "light"); }, [dark]);
  useEffect(() => { setMenuOpen(false); mainRef.current?.focus({ preventScroll: true }); window.scrollTo(0, 0); }, [location.pathname]);
  const currentCipher = ciphers.find(c => location.pathname === `/cipher/${c.id}`);
  const title = location.pathname === "/" ? "Overview" : currentCipher ? cleanName(currentCipher.name) : pages.find(p => p.path === location.pathname)?.label ?? "Page not found";
  useEffect(() => { document.title = `${title} | CipherLab`; }, [title]);
  const navGroup = (label: string, paths: string[]) => <div className="nav-group"><div className="nav-heading">{label}</div>{pages.filter(p => paths.includes(p.path)).map(p => <NavLink className="nav-item" key={p.path} to={p.path}>{p.label}</NavLink>)}</div>;
  const otherPages = pages.filter(p => !["/practice", "/speedtest", "/dashboard", "/euclid", "/birthday", "/guide"].includes(p.path));
  return <div className="app"><a className="skip-link" href="#main-content">Skip to content</a><aside className="sidebar"><div className="brand-row"><NavLink className="brand" to="/"><span className="brand-mark">C</span><div>CipherLab<small>Classical encryption, explained.</small></div></NavLink><button className="menu-toggle" aria-expanded={menuOpen} aria-controls="primary-navigation" onClick={() => setMenuOpen(!menuOpen)}>{menuOpen ? "Close menu" : "Menu"}</button></div><nav id="primary-navigation" className={menuOpen ? "navigation is-open" : "navigation"} aria-label="Main navigation"><NavLink className="nav-item overview-nav" to="/" end>Overview</NavLink><div className="nav-group"><div className="nav-heading">Ciphers</div>{ciphers.map(c => <NavLink className="nav-item" key={c.id} to={`/cipher/${c.id}`}><span className="nav-monogram" aria-hidden="true">{cipherMeta[c.id]?.mark ?? "Cc"}</span>{cleanName(c.name)}</NavLink>)}</div>{navGroup("Training", ["/practice", "/speedtest", "/dashboard"])}{navGroup("Tools & labs", ["/euclid", "/birthday"])}{otherPages.length > 0 && <div className="nav-group"><div className="nav-heading">More</div>{otherPages.map(p => <NavLink className="nav-item" key={p.path} to={p.path}>{p.label}</NavLink>)}</div>}{navGroup("Help", ["/guide"])}<div className="sidebar-bottom"><button className="theme-toggle" onClick={() => setDark(!dark)}>{dark ? "Switch to light theme" : "Switch to dark theme"}</button><small>CLASSICAL ENCRYPTION LAB</small></div></nav></aside><div className="workspace"><header className="topbar"><div className="breadcrumb"><NavLink to="/">CipherLab</NavLink><span aria-hidden="true">/</span><span>{title}</span></div><NavLink to="/guide" className="header-help">User guide</NavLink></header><main ref={mainRef} tabIndex={-1} id="main-content" className="main"><Routes><Route path="/" element={<Home ciphers={ciphers} status={status} retry={loadCiphers} />} /><Route path="/cipher/:id" element={<CipherPage ciphers={ciphers} status={status} />} />{pages.map(p => <Route key={p.path} path={p.path} element={<p.Component />} />)}<Route path="*" element={<div className="card"><h1>Page not found</h1><p className="muted">Choose a page from the navigation or return to the overview.</p><NavLink to="/">Back to overview</NavLink></div>} /></Routes></main><footer className="app-footer"><span>CipherLab · Classical encryption, explained.</span><NavLink to="/guide">Help &amp; instructions</NavLink></footer></div></div>;
}
