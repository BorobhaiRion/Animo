import { createHash } from "node:crypto";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

/** The built app is part of the repository, so nobody needs Node.js to use it. This note tells a test which source it was built from. */
const note: Plugin = {
  name: "built-from",
  apply: "build",
  closeBundle() {
    const files = ["index.html", ...readdirSync("src").sort().map((f) => `src/${f}`)];
    const sum = createHash("sha256");
    for (const file of files) sum.update(`${file}\n${readFileSync(file, "utf8").replaceAll("\r\n", "\n")}\n`);
    writeFileSync("dist/built-from.txt", sum.digest("hex"));
  },
};

// Icons and example videos stay in "public". The engine service reads them there.
export default defineConfig({ plugins: [react(), note], build: { target: "es2023", assetsInlineLimit: 0, copyPublicDir: false } });
