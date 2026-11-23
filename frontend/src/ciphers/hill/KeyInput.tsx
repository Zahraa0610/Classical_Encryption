import { useState } from "react";
import type { KeyInputProps } from "../../core/types";

const examples: Record<number, number[][]> = {
  2: [[3, 3], [2, 5]],
  3: [[6, 24, 1], [13, 16, 10], [20, 17, 15]],
};

export default function KeyInput({ value, onChange, error }: KeyInputProps) {
  const matrix = value as (number | string)[][];
  const size = matrix.length;
  const [word, setWord] = useState("");
  const [wordError, setWordError] = useState("");

  function fillFromWord() {
    const cleaned = word.trim();
    if (!/^(?:[a-zA-Z]{4}|[a-zA-Z]{9})$/.test(cleaned)) {
      setWordError("Enter exactly 4 or 9 letters (A–Z).");
      return;
    }
    const n = cleaned.length === 4 ? 2 : 3;
    const values = Array.from(cleaned.toUpperCase(), (letter) => letter.charCodeAt(0) - 65);
    onChange(Array.from({ length: n }, (_, row) => values.slice(row * n, (row + 1) * n)));
    setWordError("");
  }

  return (
    <div>
      <label className="row">
        Matrix size
        <select value={size} onChange={(event) => onChange(examples[Number(event.target.value)])}>
          <option value={2}>2×2</option>
          <option value={3}>3×3</option>
        </select>
      </label>
      <div role="group" aria-label="Hill key matrix" style={{ display: "grid", gridTemplateColumns: `repeat(${size}, 76px)`, gap: 8, margin: "12px 0" }}>
        {matrix.map((row, i) => row.map((entry, j) => (
          <input key={`${i}-${j}`} type="number" step={1} value={entry}
            aria-label={`Key row ${i + 1} column ${j + 1}`} aria-invalid={Boolean(error)}
            onChange={(event) => {
              const next = matrix.map((values) => [...values]);
              next[i][j] = event.target.value === "" ? "" : Number(event.target.value);
              onChange(next);
            }} />
        )))}
      </div>
      <div className="row">
        <label>Key word shortcut <input value={word} placeholder="DDCF or GYBNQKURP"
          onChange={(event) => { setWord(event.target.value); setWordError(""); }} /></label>
        <button type="button" onClick={fillFromWord}>Fill matrix</button>
      </div>
      {wordError && <p className="error" role="alert">{wordError}</p>}
      <p className="muted">The shortcut fills rows from left to right using A=0, …, Z=25.
        Entries are reduced modulo 26 by the server. A key is valid only when its determinant is coprime with 26.</p>
      <p className="muted">Blocks are column vectors: C = K × P mod 26. Incomplete blocks are padded with X.
        Decryption keeps trailing Xs because they may be original letters. Case and punctuation are preserved.</p>
    </div>
  );
}
