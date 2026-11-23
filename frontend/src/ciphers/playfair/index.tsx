import type { CipherUI } from "../../core/types";
import Details from "./Details";
import KeyInput from "./KeyInput";
const ui: CipherUI = { id: "playfair", defaultKey: { key: "PLAYFAIR EXAMPLE" }, KeyInput, Details };
export default ui;
