// Sandbox entrypoint: copy the bind receipt to the output folder.
import { copyFileSync, mkdirSync } from "node:fs";

const botDir = process.env.MAKEFUN_BOT_DIR ?? "/bot";
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
mkdirSync(outDir, { recursive: true });
copyFileSync(`${botDir}/PREDICTED.json`, `${outDir}/PREDICTED.json`);
console.log("PREDICTED.json copied");
