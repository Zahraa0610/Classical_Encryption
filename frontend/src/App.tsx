import { useEffect, useState } from "react";
import { NavLink, Route, Routes, useParams } from "react-router-dom";
import { listCiphers } from "./core/api";
import CipherWorkbench from "./core/CipherWorkbench";
import { cipherUIs, pages } from "./core/discover";
import type { CipherInfo } from "./core/types";

/* STARTER shell. Student 1 owns this file (header, accounts, final layout).
   Ciphers come from the backend; pages are discovered from their folders. */
function CipherPage({ ciphers }: { ciphers: CipherInfo[] }) {
  const { id } = useParams();
  const cipher = ciphers.find((c) => c.id === id);
  if (!cipher) return <p className="muted">Loading...</p>;
  return <CipherWorkbench cipher={cipher} ui={cipherUIs[cipher.id]} />;
}

function Home({ ciphers }: { ciphers: CipherInfo[] }) {
  return (
    <div>
      <h1>CipherLab</h1>
      <p className="muted">Learn classical ciphers step by step.</p>
      {ciphers.map((c) => (
        <div className="card" key={c.id}>
          <NavLink to={`/cipher/${c.id}`}><b>{c.name}</b></NavLink>
          <p>{c.summary}</p>
        </div>
      ))}
    </div>
  );
}

export default function App() {
  const [ciphers, setCiphers] = useState<CipherInfo[]>([]);
  const [dark, setDark] = useState(false);
  useEffect(() => { listCiphers().then(setCiphers).catch(() => setCiphers([])); }, []);
  useEffect(() => { document.documentElement.dataset.theme = dark ? "dark" : "light"; }, [dark]);

  return (
    <div className="app">
      <nav className="sidebar">
        <NavLink to="/" end><b>CipherLab</b></NavLink>
        <h4>Ciphers</h4>
        {ciphers.map((c) => <NavLink key={c.id} to={`/cipher/${c.id}`}>{c.name}</NavLink>)}
        <h4>More</h4>
        {pages.map((p) => <NavLink key={p.path} to={p.path}>{p.label}</NavLink>)}
        <h4>Display</h4>
        <button onClick={() => setDark(!dark)}>{dark ? "Light mode" : "Dark mode"}</button>
      </nav>
      <main className="main">
        <Routes>
          <Route path="/" element={<Home ciphers={ciphers} />} />
          <Route path="/cipher/:id" element={<CipherPage ciphers={ciphers} />} />
          {pages.map((p) => <Route key={p.path} path={p.path} element={<p.Component />} />)}
        </Routes>
      </main>
    </div>
  );
}
