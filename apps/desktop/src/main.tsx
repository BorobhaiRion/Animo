import "@fontsource-variable/atkinson-hyperlegible-next/wght.css";
import "@fontsource-variable/unbounded/wght.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./style.css";

document.documentElement.dataset.theme = localStorage.getItem("theme") ?? "system";  // so a dark window never begins white
createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
