import type { CipherUI } from "../../core/types";
import KeyInput from "./KeyInput";

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

// Live alphabet mapping: plain row over cipher row. Letters in the current message light up.
function Details({ details, text = "", mode = "encrypt" }: { details: { shift?: number; alphabet?: string }; text?: string; mode?: "encrypt" | "decrypt" }) {
  const cipherRow = details?.alphabet;
  if (!cipherRow || cipherRow.length !== 26) return null;
  const used = new Set(text.toUpperCase().split("").filter(ch => ALPHABET.includes(ch)));
  const shift = details.shift ?? 0;
  return <div className="alpha-map">
    <div className="alpha-map-head"><span>Live alphabet mapping</span><small>Highlighted letters appear in your message</small></div>
    <div className="alpha-scroll">
      <div className="alpha-grid" role="table" aria-label={`Plain alphabet mapped to cipher alphabet with shift ${shift}`}>
        <div role="row" className="alpha-row">
          <span role="rowheader" className="alpha-label">Plain</span>
          {ALPHABET.split("").map((ch, i) => { const on = mode === "encrypt" ? used.has(ch) : used.has(cipherRow[i]); return <span role="cell" key={ch} className={on ? "alpha-cell top on" : "alpha-cell top"}>{ch}</span>; })}
        </div>
        <div role="row" className="alpha-row">
          <span role="rowheader" className="alpha-label">Cipher</span>
          {cipherRow.split("").map((ch, i) => { const on = mode === "encrypt" ? used.has(ALPHABET[i]) : used.has(ch); return <span role="cell" key={i} className={on ? "alpha-cell bottom on" : "alpha-cell bottom"}>{ch}</span>; })}
        </div>
      </div>
    </div>
    <p className="alpha-rule">{mode === "encrypt"
      ? `A → ${cipherRow[0]}, B → ${cipherRow[1]} … every letter moves ${shift} places forward`
      : `Read the bottom row back to the top: ${cipherRow[0]} → A, ${cipherRow[1]} → B …`}</p>
  </div>;
}

// DEMO: the reference pattern for a cipher's frontend folder.
const ui: CipherUI = {
  id: "caesar",
  defaultKey: { shift: 3 },
  KeyInput,
  Details,
};
export default ui;
