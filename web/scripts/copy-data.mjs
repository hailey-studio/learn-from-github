// Copy ../data (pipeline output) into web/data so the app can read it at build time,
// including on Vercel where the project root is web/.
import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "..", "..", "data");
const dst = join(here, "..", "data");

if (!existsSync(join(src, "index.json"))) {
  if (existsSync(join(dst, "index.json"))) {
    console.log("[copy-data] ../data missing, keeping existing web/data");
    process.exit(0);
  }
  console.error("[copy-data] No data yet. Run the pipeline first: cd pipeline && .venv/bin/python -m lfg.run");
  process.exit(1);
}
rmSync(dst, { recursive: true, force: true });
mkdirSync(dst, { recursive: true });
cpSync(src, dst, { recursive: true, filter: (p) => !p.endsWith(".html") });
console.log("[copy-data] copied ../data → web/data");
