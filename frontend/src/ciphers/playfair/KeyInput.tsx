import type { KeyInputProps } from "../../core/types";
export default function KeyInput({ value, onChange }: KeyInputProps) {
  const key = typeof value === "string" ? value : String((value as { key?: unknown })?.key ?? "");
  return <label className="row">Keyword or phrase<input value={key} maxLength={100} autoComplete="off" spellCheck={false} placeholder="For example: PLAYFAIR EXAMPLE" onChange={(e) => onChange({ key: e.target.value })} /></label>;
}
