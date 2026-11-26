import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { NavLink } from "react-router-dom";
import { decrypt, encrypt, validateKey } from "./api";
import { Icon } from "./Icons";
import { cipherMeta, cleanName, levelClass } from "./meta";
import StepViewer from "./StepViewer";
import type { CipherInfo, CipherUI, Step } from "./types";

const MAX_FILE_BYTES = 1_000_000;
type KeyCheck = { state: "idle" | "checking" | "ok" | "bad"; message?: string; details?: any };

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
  const [keyCheck, setKeyCheck] = useState<KeyCheck>({ state: "idle" });
  const checkId = useRef(0);
  const fileInput = useRef<HTMLInputElement>(null);
  const stepsRef = useRef<HTMLDivElement>(null);
  const meta = cipherMeta[cipher.id];
  useEffect(() => {
    setKeyValue(ui?.defaultKey ?? ""); setRawKey(""); setOutput(""); setSteps([]);
    setDetails(null); setError(undefined); setTab(-1); setKeyCheck({ state: "idle" });
  }, [cipher.id]);
  function changed() { setStale(true); setNotice(""); setError(undefined); }
  function currentKey(): unknown {
    if (ui) return keyValue;
    try { return JSON.parse(rawKey); } catch { return rawKey; }
  }
  // Inline key validation: ask the server shortly after the key stops changing.
  useEffect(() => {
    if (!ui && !rawKey.trim()) { setKeyCheck({ state: "idle" }); return; }
    const id = ++checkId.current;
    setKeyCheck(k => ({ ...k, state: "checking" }));
    const timer = window.setTimeout(async () => {
      try {
        const res = await validateKey(cipher.id, currentKey());
        if (id !== checkId.current) return;
        setKeyCheck(res.ok ? { state: "ok", details: res.details } : { state: "bad", message: res.error });
      } catch { if (id === checkId.current) setKeyCheck({ state: "idle" }); }
    }, 350);
    return () => window.clearTimeout(timer);
  }, [cipher.id, keyValue, rawKey]);
  async function loadFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > MAX_FILE_BYTES) { setError("That file is larger than 1 MB. Choose a smaller .txt file."); return; }
    try { setText(await file.text()); changed(); setNotice(`Loaded ${file.name}.`); }
    catch { setError("Could not read that file. Choose a plain .txt file."); }
  }
  function saveFile() {
    const url = URL.createObjectURL(new Blob([output], { type: "text/plain;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url; a.download = `${cipher.id}-${completedMode === "decrypt" ? "decrypted" : "encrypted"}.txt`;
    document.body.appendChild(a); a.click(); a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    setNotice("Saved as a .txt file.");
  }
  async function run() {
    if (busy) return;
    setBusy(true); setError(undefined); setNotice(""); setOutput(""); setSteps([]); setDetails(null); setCompletedMode(null);
    try {
      const res = await (mode === "encrypt" ? encrypt : decrypt)(cipher.id, text, currentKey());
      if (!res.ok) { setError(res.error); return; }
      setOutput(res.output); setSteps(res.steps); setDetails(res.details); setCompletedMode(mode); setStale(false);
      setNotice(mode === "encrypt" ? "Message encrypted. Walk through the steps below." : "Message decrypted. Walk through the steps below.");
    } catch { setError("Could not connect to the server. Check that the Flask backend is running, then try again."); }
    finally { setBusy(false); }
  }
  async function copyOutput() {
    try { await navigator.clipboard.writeText(output); setNotice("Copied to clipboard."); }
    catch { setNotice("Select the result and copy it using your keyboard or device's copy menu."); }
  }
  function reuseOutput() {
    setText(output); setOutput(""); setSteps([]); setDetails(null); setCompletedMode(null);
    setMode(completedMode === "encrypt" ? "decrypt" : "encrypt"); setError(undefined); setStale(false);
    setNotice("Result moved to the input and the operation reversed. Keep the same key to check the round trip.");
  }
  function clearAll() {
    setText(""); setOutput(""); setSteps([]); setDetails(null); setCompletedMode(null); setError(undefined); setNotice(""); setStale(false);
  }
  const tabs = ui?.extraTabs ?? [];
  const shownDetails = keyCheck.state === "ok" ? keyCheck.details : details;
  const Extra = tab >= 0 ? tabs[tab]?.Component : null;
  const keyError = error ?? (keyCheck.state === "bad" ? keyCheck.message : undefined);
  const canRun = !!text.trim() && keyCheck.state !== "bad";
  const resultTitle = completedMode === "decrypt" ? "Decrypted result" : completedMode === "encrypt" ? "Encrypted result" : "Result";

  return <div className="workbench">
    <div className="wb-head">
      <div className="wb-title">
        <div className="wb-tags"><span className="eyebrow">CIPHER WORKBENCH</span>{meta && <><span className={`tag ${levelClass(meta.level)}`}>{meta.level}</span><span className="tag">{meta.category}</span></>}</div>
        <h1>{cleanName(cipher.name)}</h1>
        <p className="muted">{cipher.summary}</p>
      </div>
      <div className="wb-head-actions">
        {!Extra && <div className="segmented segmented-lg" role="group" aria-label="Cipher operation">
          <button disabled={busy} aria-pressed={mode === "encrypt"} onClick={() => { setMode("encrypt"); changed(); }}>Encrypt</button>
          <button disabled={busy} aria-pressed={mode === "decrypt"} onClick={() => { setMode("decrypt"); changed(); }}>Decrypt</button>
        </div>}
        <NavLink className="button" to="/guide">{Icon.help({ size: 16 })}How it works</NavLink>
      </div>
    </div>

    {tabs.length > 0 && <div className="segmented wb-tabs" role="group" aria-label="Workbench view">
      <button aria-pressed={tab === -1} onClick={() => setTab(-1)}>Encrypt / Decrypt</button>
      {tabs.map((t, n) => <button key={t.label} aria-pressed={tab === n} onClick={() => setTab(n)}>{t.label}</button>)}
    </div>}

    {Extra ? <Extra /> : <>
      <section className="card wb-key" aria-labelledby="wb-key-title">
        <div className="wb-key-input">
          <div className="wb-step-title"><span className="step-num" aria-hidden="true">1</span><h2 id="wb-key-title">Key</h2></div>
          <fieldset disabled={busy} className="key-fields">
            {ui ? <ui.KeyInput value={keyValue} onChange={value => { setKeyValue(value); changed(); }} error={keyError} />
              : <label>Key (JSON or text)<input style={{ width: "100%" }} placeholder='Example: {"shift": 3}' value={rawKey} onChange={e => { setRawKey(e.target.value); changed(); }} /></label>}
          </fieldset>
          <p className={`key-status key-${keyCheck.state}`} role="status" aria-live="polite">
            {keyCheck.state === "checking" ? "Checking key…" : keyCheck.state === "ok" ? <>{Icon.check({ size: 16 })} Valid key · use the same key to decrypt</> : keyCheck.state === "bad" ? <>{Icon.x({ size: 16 })} {keyCheck.message}</> : ""}
          </p>
        </div>
        {ui?.Details && shownDetails && <div className="wb-key-preview">
          {cipher.id !== "caesar" && <p className="details-caption">{keyCheck.state === "ok" ? "Live preview of the current key" : "Key used in the last run"}</p>}
          <ui.Details details={shownDetails} text={text} mode={mode} />
        </div>}
      </section>

      <section className="wb-flow" aria-label="Message and result">
        <div className="card wb-panel">
          <div className="panel-heading"><div className="wb-step-title"><span className="step-num" aria-hidden="true">2</span><h2><label htmlFor="cipher-input">{mode === "encrypt" ? "Original message" : "Encrypted message"}</label></h2></div><span>{text.length} characters</span></div>
          <textarea id="cipher-input" className="cipher-text" spellCheck={false} disabled={busy} placeholder={mode === "encrypt" ? "Type your message here…" : "Paste your encrypted message here…"} value={text}
            onChange={e => { setText(e.target.value); changed(); }}
            onKeyDown={e => { if ((e.metaKey || e.ctrlKey) && e.key === "Enter" && canRun && !busy) { e.preventDefault(); void run(); } }} />
          <div className="row wb-actions">
            {mode === "encrypt" && <button disabled={busy} onClick={() => { setText("MEET ME AT THE SECRET GATE"); changed(); }}>Try a sample</button>}
            <button disabled={busy} onClick={() => fileInput.current?.click()}>{Icon.upload({ size: 15 })}Load .txt</button>
            <input ref={fileInput} type="file" accept=".txt,text/plain" hidden onChange={loadFile} />
            <button className="ghost" disabled={busy || !text} onClick={clearAll}>Clear</button>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
        </div>

        <div className="wb-run">
          <button className="primary run-button" disabled={!canRun} aria-busy={busy} onClick={run} title="Ctrl/⌘ + Enter">
            {busy ? "Working…" : mode === "encrypt" ? "Encrypt" : "Decrypt"}{!busy && Icon.arrowRight({ size: 18, className: "run-arrow" })}
          </button>
        </div>

        <div className={output ? "card wb-panel wb-result has-output" : "card wb-panel wb-result"} aria-busy={busy}>
          <div className="panel-heading"><div className="wb-step-title"><span className="step-num" aria-hidden="true">3</span><h2><label htmlFor="cipher-output">{resultTitle}</label></h2></div><span>{output ? `${output.length} characters` : "No result yet"}</span></div>
          <textarea id="cipher-output" className="cipher-text cipher-output" placeholder="Your result will appear here." value={output} readOnly />
          <div className="row wb-actions">
            <button disabled={!output || busy} onClick={copyOutput}>{Icon.copy({ size: 15 })}Copy</button>
            <button disabled={!output || busy} onClick={saveFile}>{Icon.download({ size: 15 })}Save .txt</button>
            <button className="accent-outline" disabled={!output || busy || stale} onClick={reuseOutput}>{Icon.mono({ size: 15 })}{completedMode === "decrypt" ? "Encrypt this result" : "Decrypt this result"}</button>
          </div>
          <p className="result-status" role="status">{stale && completedMode ? "Input, key, or operation changed. Run again to update this result." : notice || "Ready when you are."}</p>
        </div>
      </section>

      <section className="card wb-steps" aria-labelledby="wb-steps-title" ref={stepsRef}>
        <div className="section-heading"><div><h2 id="wb-steps-title">Calculation steps</h2><p className="muted">Every transformation, one step at a time. Click a chip to jump to it.</p></div><span className="pill">{steps.length} steps</span></div>
        <StepViewer steps={steps} />
      </section>
    </>}
  </div>;
}
