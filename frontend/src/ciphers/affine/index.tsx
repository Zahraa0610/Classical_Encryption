import type { CipherUI } from "../../core/types";
import Crack from "./Crack";
import Details from "./Details";
import KeyInput from "./KeyInput";

const ui: CipherUI = {
  id: "affine",
  defaultKey: { a: 5, b: 8 },
  KeyInput,
  Details,
  extraTabs: [{ label: "Crack", Component: Crack }],
};
export default ui;
