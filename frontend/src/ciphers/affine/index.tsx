import type { CipherUI } from "../../core/types";
import Details from "./Details";
import KeyInput from "./KeyInput";

const ui: CipherUI = {
  id: "affine",
  defaultKey: { a: 5, b: 8 },
  KeyInput,
  Details,
};
export default ui;
