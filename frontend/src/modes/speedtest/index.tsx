import type { PageEntry } from "../../core/types";
import SpeedTest from "./SpeedTest";

const page: PageEntry = { path: "/speedtest", label: "Speed Test", Component: SpeedTest, order: 20 };
export default page;
