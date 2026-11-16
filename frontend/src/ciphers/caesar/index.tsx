import type { CipherUI } from "../../core/types";
import KeyInput from "./KeyInput";

// DEMO: the reference pattern for a cipher's frontend folder.
const ui: CipherUI = {
  id: "caesar",
  defaultKey: { shift: 3 },
  KeyInput,
  Details: ({ details }) => (
    <p>Shifted alphabet: <span className="mono">{details.alphabet}</span></p>
  ),
};
export default ui;
