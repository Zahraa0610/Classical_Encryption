import type { CipherUI } from "../../core/types";
import Details from "./Details";
import KeyInput from "./KeyInput";

const ui: CipherUI = {
  id: "mono",
  defaultKey: "QWERTYUIOPASDFGHJKLZXCVBNM",
  KeyInput,
  Details,
};
export default ui;
