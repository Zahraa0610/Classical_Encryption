import type { CipherUI } from "../../core/types";
import KeyInput from "./KeyInput";
import Details from "./Details";

const ui: CipherUI = {
  id: "hill",
  defaultKey: [[3, 3], [2, 5]],
  KeyInput,
  Details,
};

export default ui;
