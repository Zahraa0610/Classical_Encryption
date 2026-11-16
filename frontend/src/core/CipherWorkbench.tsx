import { useEffect, useState } from "react";
import { decrypt, encrypt } from "./api";
import StepViewer from "./StepViewer";
import type { CipherInfo, CipherUI, Step } from "./types";

/* STARTER workbench. Student 1 polishes it (copy, swap, load/save .txt, tabs layout).
   Props must stay { cipher, ui? }. If a cipher has no frontend folder yet, the key
   is typed as raw JSON, so a backend cipher is usable before its UI exists. */
export default function CipherWorkbench({ cipher, ui }: { cipher: CipherInfo; ui?: CipherUI }) {
  const [keyValue, setKeyValue] = useState<unknown>(ui?.defaultKey ?? "");
  const [rawKey, setRawKey] = useState("");
  const [text, setText] = useState("");
  const [output, setOutput] = useState("");
  const [steps, setSteps] = useState<Step[]>([]);
  const [details, setDetails] = useState<any>(null);
  const [error, setError] = useState<string | undefined>();
  const [tab, setTab] = useState(-1);

  useEffect(() => {
    setKeyValue(ui?.defaultKey ?? ""); setRawKey(""); setOutput(""); setSteps([]);
    setDetails(null); setError(undefined); setTab(-1);
  }, [cipher.id]);

  function currentKey(): unknown {
    if (ui) return keyValue;
    try { return JSON.parse(rawKey); } catch { return rawKey; }
  }

  async function run(fn: typeof encrypt) {
    const res = await fn(cipher.id, text, currentKey());
    if (!res.ok) { setError(res.error); return; }
    setError(undefined); setOutput(res.output); setSteps(res.steps); setDetails(res.details);
  }

  const tabs = ui?.extraTabs ?? [];
  const Extra = tab >= 0 ? tabs[tab].Component : null;

  return (
    <div>
      <h1>{cipher.name}</h1>
      <p className="muted">{cipher.summary}</p>
      {tabs.length > 0 && (
        <div className="row" style={{ marginBottom: 12 }}>
          <button className={tab === -1 ? "primary" : ""} onClick={() => setTab(-1)}>Encrypt / Decrypt</button>
          {tabs.map((t, n) => (
            <button key={t.label} className={tab === n ? "primary" : ""} onClick={() => setTab(n)}>{t.label}</button>
          ))}
        </div>
      )}
      {Extra ? <Extra /> : (
        <>
          <div className="card">
            <h3>Key</h3>
            {ui ? <ui.KeyInput value={keyValue} onChange={setKeyValue} error={error} /> : (
              <input style={{ width: "100%" }} placeholder='Key as JSON, e.g. {"shift": 3}' value={rawKey}
                onChange={(e) => setRawKey(e.target.value)} />
            )}
            {error && <p className="error">{error}</p>}
          </div>
          <div className="cols">
            <div className="card">
              <h3>Input</h3>
              <textarea value={text} onChange={(e) => setText(e.target.value)} />
              <div className="row">
                <button className="primary" onClick={() => run(encrypt)}>Encrypt</button>
                <button onClick={() => run(decrypt)}>Decrypt</button>
              </div>
            </div>
            <div className="card">
              <h3>Output</h3>
              <textarea value={output} readOnly />
            </div>
          </div>
          {ui?.Details && details && <div className="card"><ui.Details details={details} /></div>}
          <h3>Steps</h3>
          <StepViewer steps={steps} />
        </>
      )}
    </div>
  );
}
