import type { CipherUI } from "../../core/types";
import Details from "./Details";
import KeyInput from "./KeyInput";
const ui: CipherUI = { id: "vigenere", defaultKey: { key: "LEMON" }, KeyInput, Details };
export default ui;
