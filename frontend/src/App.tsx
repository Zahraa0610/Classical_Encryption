import { useEffect, useRef, useState } from "react";
import { NavLink, Route, Routes, useLocation, useParams } from "react-router-dom";
import { listAttempts, listCiphers, saveTheme, whoAmI } from "./core/api";
import CipherWorkbench from "./core/CipherWorkbench";
import { cipherUIs, pages } from "./core/discover";
import { Icon } from "./core/Icons";
import { cipherMeta, cipherOrder, cleanName, levelClass, levels, pageMeta } from "./core/meta";
import UserMenu from "./core/UserMenu";
import type { Attempt, CipherInfo, Me, Theme } from "./core/types";

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

function CipherPage({ ciphers, status }: { ciphers: CipherInfo[]; status: string }) {
  const { id } = useParams();
  const cipher = ciphers.find(c => c.id === id);
  if (!cipher) return <div className="card"><h1>{status.startsWith("Loading") ? "Loading cipher" : "Cipher unavailable"}</h1><p className="muted">{status || "This cipher is not available. Choose one from the cipher library."}</p><NavLink to="/">Back to overview</NavLink></div>;
  return <CipherWorkbench key={cipher.id} cipher={cipher} ui={cipherUIs[cipher.id]} />;
}

function CipherWheel() {
  return <div className="cl-wheel" role="img" aria-label="Cipher wheel with a shift of 3: A maps to D">
    <div className="wheel-ring outer-dash" /><div className="wheel-ring outer" />
    {ALPHABET.split("").map((letter, i) => <span key={letter} className={i === 0 ? "wheel-letter outer-letter lead" : "wheel-letter outer-letter"} style={{ transform: `rotate(${i * 360 / 26}deg) translateY(-118px)` }}>{letter}</span>)}
    <div className="cl-wheel-inner">
      <div className="wheel-ring inner" />
      {ALPHABET.split("").map((_, i) => <span key={i} className={i === 0 ? "wheel-letter inner-letter lead" : "wheel-letter inner-letter"} style={{ transform: `rotate(${i * 360 / 26}deg) translateY(-82px)` }}>{ALPHABET[(i + 3) % 26]}</span>)}
    </div>
    <div className="cl-wheel-core"><strong>+3</strong><span>A → D</span></div>
  </div>;
}

function Home({ ciphers, status, retry, me }: { ciphers: CipherInfo[]; status: string; retry: () => void; me: Me | null }) {
  const [attempts, setAttempts] = useState<Attempt[] | null>(null);
  const [error, setError] = useState(false);
  const [query, setQuery] = useState("");
  useEffect(() => { listAttempts().then(a => { if (!Array.isArray(a)) throw new Error(); setAttempts(a); }).catch(() => setError(true)); }, []);
  const correct = (attempts ?? []).reduce((sum, a) => sum + a.correct, 0);
  const total = (attempts ?? []).reduce((sum, a) => sum + a.total, 0);
  const level = Math.floor(correct / 10) + 1;
  const toNext = 10 - (correct % 10);
  const q = query.toLowerCase().trim();
  const filtered = ciphers.filter(c => `${c.name} ${c.summary} ${cipherMeta[c.id]?.category ?? ""} ${cipherMeta[c.id]?.level ?? ""}`.toLowerCase().includes(q));
  const firstCipher = ciphers[0]?.id ?? "caesar";
  const known = (id: string) => !!cipherMeta[id];
  const groups = [...levels.map(l => ({ ...l, items: filtered.filter(c => cipherMeta[c.id]?.level === l.level) })),
    { level: "More", className: "lvl-more", note: "other ciphers", items: filtered.filter(c => !known(c.id)) }].filter(g => g.items.length);
  const show = (v: string | number) => attempts ? v : "—";
  const trainPages = pages.filter(p => p.path !== "/guide");

  return <div className="overview">
    <section className="home-hero">
      <div className="hero-copy">
        <span className="eyebrow">{ciphers.length || 6} CLASSICAL CIPHERS · EVERY STEP SHOWN</span>
        <h1>Crack the code.<br /><span>Become the cipher.</span></h1>
        <p>Encrypt a message, then follow every transformation letter by letter. Practise predicting steps and race the clock when you're ready.</p>
        <div className="row">
          <NavLink className="button primary button-lg" to={`/cipher/${firstCipher}`}>Start with {cleanName(ciphers[0]?.name ?? "Caesar")}{Icon.arrowRight({ size: 16 })}</NavLink>
          <NavLink className="button button-lg" to="/practice">Enter training</NavLink>
        </div>
      </div>
      <CipherWheel />
    </section>

    <section className="stat-tiles" aria-label="Your progress">
      <div className="stat-tile"><span className="stat-label">Codebreaker level</span><strong>{show(level)}</strong>
        <div className="stat-bar" aria-hidden="true"><div style={{ width: attempts ? `${((correct % 10) / 10) * 100}%` : "0%" }} /></div>
        <span className="stat-note">{attempts ? `${toNext} correct answer${toNext === 1 ? "" : "s"} to level ${level + 1}` : "Loading…"}</span></div>
      <div className="stat-tile"><span className="stat-label">Experience</span><strong>{show(correct * 10)} <small>XP</small></strong><span className="stat-note">10 XP per correct answer</span></div>
      <div className="stat-tile"><span className="stat-label">Questions answered</span><strong>{show(total)}</strong><span className="stat-note">Across practice and speed tests</span></div>
      <div className="stat-tile"><span className="stat-label">Accuracy</span><strong>{total ? `${Math.round(correct / total * 100)}%` : "—"}</strong><span className="stat-note">{total ? `${correct} of ${total} correct` : "Shown after your first run"}</span></div>
    </section>
    <p className="session-line muted">{error ? "Results are unavailable. Check that the Flask backend is running, then reload the page." : me?.user ? `Signed in as ${me.user.name}. Your results are saved to your account.` : "You're a guest: results are kept for this browser session. "}
      {!error && !me?.user && <button className="link-button inline" onClick={() => window.dispatchEvent(new CustomEvent("cipherlab:auth", { detail: "signup" }))}>Sign up to keep them</button>}
      {!error && <> · <NavLink to="/dashboard">Open dashboard</NavLink></>}</p>

    <section id="cipher-library" aria-labelledby="path-title">
      <div className="section-heading">
        <div><h2 id="path-title">Learning path</h2><p className="muted">Ciphers ordered from a simple shift to matrix arithmetic.</p></div>
        <label className="search-pill">{Icon.search({ size: 16 })}<span className="sr-only">Find a cipher</span><input type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="Find a cipher" /></label>
      </div>
      {status && <div className="connection-notice" role="status"><strong>{status.startsWith("Loading") ? "Loading cipher library" : "Cipher library unavailable"}</strong><p>{status}</p><button onClick={retry}>Reload cipher list</button></div>}
      <div className="path-columns">
        {groups.map(g => <div key={g.level} className={`path-column ${g.className}`}>
          <div className="path-column-head"><span className="lvl-dot" aria-hidden="true" /><strong>{g.level}</strong><span className="muted">· {g.note}</span></div>
          {g.items.map(c => { const m = cipherMeta[c.id]; return <NavLink key={c.id} to={`/cipher/${c.id}`} className={`lp-card ${levelClass(m?.level)}`}>
            <div className="lp-card-head"><span className="lp-icon" aria-hidden="true">{Icon[m?.icon ?? "cipher"]({ size: 18 })}</span><h3>{cleanName(c.name)}</h3><span className="muted small">{m?.category ?? "Classical cipher"}</span></div>
            {m?.example ? <div className="example-strip"><span>{m.example.from}</span><span className="ex-arrow" aria-hidden="true">→</span><span className="ex-out">{m.example.to}</span><span className="ex-key">{m.example.key}</span></div> : <p className="muted small">{c.summary}</p>}
            <span className="lp-action">Open workbench →</span>
          </NavLink>; })}
        </div>)}
      </div>
      {!status && filtered.length === 0 && <div className="card"><h3>No matching ciphers</h3><p className="muted">Try another name or clear your search to see the full library.</p><button onClick={() => setQuery("")}>Clear search</button></div>}
    </section>

    <section aria-labelledby="explore-title">
      <div className="section-heading"><div><h2 id="explore-title">Train and explore</h2><p className="muted">Practice, timed tests, tools and classroom modes.</p></div><span className="pill">{trainPages.length} pages</span></div>
      <div className="explore-grid">{trainPages.map(p => { const m = pageMeta[p.path]; return <NavLink key={p.path} to={p.path} className={`explore-card${p.path === "/speedtest" ? " feature" : ""}`}>
        <span className="explore-icon" aria-hidden="true">{Icon[m?.icon ?? "sparkle"]({ size: 24 })}</span>
        <span className="explore-tag">{m?.tag ?? "PAGE"}</span>
        <strong>{p.label}</strong>
        <span className="explore-text">{m?.text ?? "Open this page."}</span>
      </NavLink>; })}</div>
    </section>

    <div className="guide-callout"><p><strong>New to CipherLab?</strong> The user guide walks you through your first encrypted message in five minutes.</p><NavLink to="/guide">Read the user guide</NavLink></div>
  </div>;
}

const THEME_KEY = "cipherlab-theme";
const storedTheme = (): Theme => { try { return localStorage.getItem(THEME_KEY) === "light" ? "light" : "dark"; } catch { return "dark"; } };
const navGroups: { label: string; paths: string[] }[] = [
  { label: "Training", paths: ["/practice", "/speedtest", "/dashboard"] },
  { label: "Tools & labs", paths: ["/euclid", "/birthday"] },
  { label: "Classroom", paths: ["/play", "/teach"] },
];

export default function App() {
  const [ciphers, setCiphers] = useState<CipherInfo[]>([]);
  const [status, setStatus] = useState("Loading available ciphers…");
  const [theme, setTheme] = useState<Theme>(storedTheme);
  const [me, setMe] = useState<Me | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const mainRef = useRef<HTMLElement>(null);
  async function loadCiphers() {
    setStatus("Loading available ciphers…");
    try { const list = await listCiphers(); if (!Array.isArray(list)) throw new Error(); setCiphers([...list].sort((a, b) => { const ai = cipherOrder.indexOf(a.id), bi = cipherOrder.indexOf(b.id); return (ai < 0 ? 99 : ai) - (bi < 0 ? 99 : bi); })); setStatus(list.length ? "" : "No ciphers are registered on this server."); }
    catch { setStatus("Could not connect to the server. Start the Flask backend (port 5000) and try again."); }
  }
  // Signed-in users get their saved theme; guests keep the one stored in this browser.
  function applyMe(next: Me) { setMe(next); if (next.user) setTheme(next.user.theme); }
  useEffect(() => { void loadCiphers(); whoAmI().then(m => { if (m?.ok) applyMe(m); }).catch(() => { /* offline: stay a guest */ }); }, []);
  useEffect(() => { document.documentElement.dataset.theme = theme; try { localStorage.setItem(THEME_KEY, theme); } catch { /* private mode */ } }, [theme]);
  function toggleTheme() {
    const next: Theme = theme === "dark" ? "light" : "dark";
    setTheme(next);
    saveTheme(next).catch(() => { /* still remembered in this browser */ });
  }
  useEffect(() => { setMenuOpen(false); mainRef.current?.focus({ preventScroll: true }); window.scrollTo(0, 0); }, [location.pathname]);
  const currentCipher = ciphers.find(c => location.pathname === `/cipher/${c.id}`);
  const currentPage = pages.find(p => p.path === location.pathname);
  const title = location.pathname === "/" ? "Overview" : currentCipher ? cleanName(currentCipher.name) : currentPage?.label ?? "Page not found";
  useEffect(() => { document.title = `${title} | CipherLab`; }, [title]);
  // Pages reload their data (attempts, dashboard) when the signed-in identity changes.
  const identity = me?.user ? `user-${me.user.id}` : "guest";
  const grouped = new Set(navGroups.flatMap(g => g.paths).concat("/guide"));
  const otherPages = pages.filter(p => !grouped.has(p.path));
  const navItem = (path: string, label: string) => <NavLink className="nav-item" key={path} to={path}>{Icon[pageMeta[path]?.icon ?? "sparkle"]()}<span>{label}</span></NavLink>;
  const navGroup = (label: string, paths: string[]) => { const items = pages.filter(p => paths.includes(p.path)); return items.length ? <div className="nav-group" key={label}><div className="nav-heading">{label}</div>{items.map(p => navItem(p.path, p.label))}</div> : null; };
  const guide = pages.find(p => p.path === "/guide");

  return <div className="app"><a className="skip-link" href="#main-content">Skip to content</a>
    <aside className="sidebar">
      <div className="brand-row"><NavLink className="brand" to="/"><span className="brand-mark" aria-hidden="true">C</span><span className="brand-text">CipherLab<small>Classical encryption, explained</small></span></NavLink>
        <button className="menu-toggle" aria-expanded={menuOpen} aria-controls="primary-navigation" onClick={() => setMenuOpen(!menuOpen)}>{Icon.menu({ size: 16 })}{menuOpen ? "Close" : "Menu"}</button></div>
      <nav id="primary-navigation" className={menuOpen ? "navigation is-open" : "navigation"} aria-label="Main navigation">
        <NavLink className="nav-item" to="/" end>{Icon.overview()}<span>Overview</span></NavLink>
        <div className="nav-group"><div className="nav-heading">Ciphers</div>
          {ciphers.map(c => { const m = cipherMeta[c.id]; return <NavLink className="nav-item" key={c.id} to={`/cipher/${c.id}`}>{Icon[m?.icon ?? "cipher"]()}<span>{cleanName(c.name)}</span>{m && <span className={`nav-level ${levelClass(m.level)}`} title={m.level}><span className="sr-only">{m.level}</span></span>}</NavLink>; })}
          {!ciphers.length && <p className="nav-empty">{status.startsWith("Loading") ? "Loading…" : "Server offline"}</p>}
        </div>
        {navGroups.map(g => navGroup(g.label, g.paths))}
        {otherPages.length > 0 && <div className="nav-group"><div className="nav-heading">More</div>{otherPages.map(p => navItem(p.path, p.label))}</div>}
        {guide && <div className="nav-group"><div className="nav-heading">Help</div>{navItem(guide.path, guide.label)}</div>}
        <div className="sidebar-bottom">
          <div className="account-card">
            <div className="account-row"><span className="avatar" aria-hidden="true">{me?.user ? me.user.name.slice(0, 1).toUpperCase() : "G"}</span>
              <span><strong>{me?.user ? me.user.name : "Guest"}</strong><small>{me?.user ? "Progress saved to your account" : "Progress kept this session"}</small></span></div>
            {!me?.user && <button className="link-button" onClick={() => window.dispatchEvent(new CustomEvent("cipherlab:auth", { detail: "signup" }))}>Sign up to save it</button>}
          </div>
        </div>
      </nav>
    </aside>
    <div className="workspace">
      <header className="topbar">
        <nav className="breadcrumb" aria-label="Breadcrumb"><NavLink to="/">CipherLab</NavLink>{currentCipher && <><span aria-hidden="true">/</span><span>Ciphers</span></>}<span aria-hidden="true">/</span><span aria-current="page">{title}</span></nav>
        <div className="topbar-actions"><NavLink to="/guide" className="header-help">User guide</NavLink>
          <button className="icon-button theme-toggle" onClick={toggleTheme} aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"} title={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}>{theme === "dark" ? Icon.sun() : Icon.moon()}</button>
          <UserMenu me={me} onChange={applyMe} /></div>
      </header>
      <main ref={mainRef} tabIndex={-1} id="main-content" className="main"><Routes key={identity}><Route path="/" element={<Home ciphers={ciphers} status={status} retry={loadCiphers} me={me} />} /><Route path="/cipher/:id" element={<CipherPage ciphers={ciphers} status={status} />} />{pages.map(p => <Route key={p.path} path={p.path} element={<p.Component />} />)}<Route path="*" element={<div className="card"><h1>Page not found</h1><p className="muted">Choose a page from the navigation or return to the overview.</p><NavLink to="/">Back to overview</NavLink></div>} /></Routes></main>
      <footer className="app-footer"><span>CipherLab · Classical encryption, explained.</span><NavLink to="/guide">Help &amp; instructions</NavLink></footer>
    </div>
  </div>;
}
