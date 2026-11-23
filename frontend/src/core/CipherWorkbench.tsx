import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { decrypt, encrypt } from "./api";
import StepViewer from "./StepViewer";
import type { CipherInfo, CipherUI, Step } from "./types";

export default function CipherWorkbench({ cipher, ui }: { cipher: CipherInfo; ui?: CipherUI }) {
  const [keyValue, setKeyValue] = useState<unknown>(ui?.defaultKey ?? "");
  const [rawKey, setRawKey] = useState("");
  const [text, setText] = useState("");
  const [output, setOutput] = useState("");
  const [steps, setSteps] = useState<Step[]>([]);
  const [details, setDetails] = useState<any>(null);
  const [error, setError] = useState<string>();
  const [tab, setTab] = useState(-1);
  const [mode, setMode] = useState<"encrypt" | "decrypt">("encrypt");
  const [completedMode, setCompletedMode] = useState<"encrypt" | "decrypt" | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [stale, setStale] = useState(false);
  useEffect(() => {
    setKeyValue(ui?.defaultKey ?? ""); setRawKey(""); setOutput(""); setSteps([]);
    setDetails(null); setError(undefined); setTab(-1);
  }, [cipher.id]);
  function changed() { setStale(true); setNotice(""); setError(undefined); }
  function currentKey(): unknown {
    if (ui) return keyValue;
    try { return JSON.parse(rawKey); } catch { return rawKey; }
  }
  async function run() {
    setBusy(true); setError(undefined); setNotice(""); setOutput(""); setSteps([]); setDetails(null); setCompletedMode(null);
    try {
      const res = await (mode === "encrypt" ? encrypt : decrypt)(cipher.id, text, currentKey());
      if (!res.ok) { setError(res.error); return; }
      setOutput(res.output); setSteps(res.steps); setDetails(res.details); setCompletedMode(mode); setStale(false);
      setNotice(mode === "encrypt" ? "Message encrypted successfully." : "Message decrypted successfully.");
    } catch { setError("Could not connect to the server. Check your connection and try again."); }
    finally { setBusy(false); }
  }
  async function copyOutput() {
    try { await navigator.clipboard.writeText(output); setNotice("Copied to clipboard."); }
    catch { setNotice("Select the result and copy it using your keyboard or device's copy menu."); }
  }
  function reuseOutput() {
    setText(output); setOutput(""); setSteps([]); setDetails(null); setCompletedMode(null);
    setMode(completedMode === "encrypt" ? "decrypt" : "encrypt"); setError(undefined); setStale(false);
    setNotice("Result moved to the input. The operation has been reversed; keep the same key to check your result.");
  }
  const tabs = ui?.extraTabs ?? [];
  const Extra = tab >= 0 ? tabs[tab]?.Component : null;
  return <div className="workbench">
    <div className="workbench-head"><div><div className="eyebrow">CIPHER WORKBENCH</div><h1>{cipher.name.replace(" (demo)", "")}</h1><p className="muted">{cipher.summary}</p></div><NavLink className="button" to="/guide">How to use this</NavLink></div>
    {tabs.length > 0 && <div className="row" style={{ marginBottom: 24 }}><button aria-pressed={tab === -1} className={tab === -1 ? "primary" : ""} onClick={() => setTab(-1)}>Encrypt / Decrypt</button>{tabs.map((t, n) => <button key={t.label} aria-pressed={tab === n} className={tab === n ? "primary" : ""} onClick={() => setTab(n)}>{t.label}</button>)}</div>}
    {Extra ? <Extra /> : <>
      <div className="workflow-hint" aria-label="How to use the workbench"><span>1. Choose an operation</span><span>2. Set your key</span><span>3. Enter your message</span></div>
      <div className="mode-controls"><span>Operation</span><div className="segmented" role="group" aria-label="Cipher operation"><button disabled={busy} aria-pressed={mode === "encrypt"} onClick={() => { setMode("encrypt"); changed(); }}>Encrypt</button><button disabled={busy} aria-pressed={mode === "decrypt"} onClick={() => { setMode("decrypt"); changed(); }}>Decrypt</button></div><span>{mode === "encrypt" ? "Original message to ciphertext" : "Ciphertext to original message"}</span></div>
      <section className="card"><div className="panel-heading"><h3>Encryption key</h3><span>Use the same key to encrypt and decrypt</span></div><fieldset disabled={busy} className="key-fields">{ui ? <ui.KeyInput value={keyValue} onChange={value => { setKeyValue(value); changed(); }} error={error} /> : <label>Key (JSON or text)<input style={{ width: "100%" }} placeholder='Example: {"shift": 3}' value={rawKey} onChange={e => { setRawKey(e.target.value); changed(); }} /></label>}</fieldset></section>
      <div className="cols"><section className="card"><div className="panel-heading"><h3><label htmlFor="cipher-input">{mode === "encrypt" ? "Original message" : "Encrypted message"}</label></h3><span>{text.length} characters</span></div><p className="input-help">{mode === "encrypt" ? "Enter the text you want to encrypt." : "Paste the ciphertext and enter its original key above."}</p><textarea id="cipher-input" disabled={busy} placeholder={mode === "encrypt" ? "Type your message here…" : "Paste your encrypted message here…"} value={text} onChange={e => { setText(e.target.value); changed(); }} /><div className="row"><button className="primary" disabled={busy || !text.trim()} onClick={run}>{busy ? "Processing…" : mode === "encrypt" ? "Encrypt message" : "Decrypt message"}</button>{mode === "encrypt" && <button disabled={busy} onClick={() => { setText("MEET ME AT THE SECRET GATE"); changed(); }}>Try a sample</button>}<button disabled={busy || !text} onClick={() => { setText(""); setOutput(""); setSteps([]); setDetails(null); setCompletedMode(null); setError(undefined); setNotice(""); setStale(false); }}>Clear</button></div>{error && <p className="error" role="alert">{error}</p>}</section>
      <section className="card" aria-busy={busy}><div className="panel-heading"><h3><label htmlFor="cipher-output">{completedMode === "decrypt" ? "Decrypted result" : completedMode === "encrypt" ? "Encrypted result" : "Result"}</label></h3><span>{output ? `${output.length} characters` : "No result yet"}</span></div><p className="input-help">{stale && completedMode ? "Input, key, or operation changed. Run again to update this result." : "Your result appears here after you run the operation."}</p><textarea id="cipher-output" placeholder="Your result will appear here." value={output} readOnly /><div className="row"><button disabled={!output || busy} onClick={copyOutput}>Copy result</button><button disabled={!output || busy || stale} onClick={reuseOutput}>{completedMode === "decrypt" ? "Encrypt this result" : "Decrypt this result"}</button></div><p className="result-status" role="status">{notice || (completedMode ? "Review the calculation steps below." : "Ready when you are.")}</p></section></div>
      {ui?.Details && details && <div className="card"><ui.Details details={details} /></div>}
      <div className="section-heading"><div><h2>Calculation steps</h2><p className="muted">See how the key transforms your message.</p></div><span className="pill">{steps.length} steps</span></div><StepViewer steps={steps} />
    </>}
  </div>;
}
