// Build the web app into web/dist.   npm run build
import { cp, mkdir } from "node:fs/promises";
import { build } from "esbuild";

await mkdir("dist", { recursive: true });
await build({
  entryPoints: ["src/main.tsx"],
  bundle: true,
  minify: true,
  jsx: "automatic",
  outdir: "dist",
  define: { "process.env.NODE_ENV": '"production"' },
  logLevel: "info",
});
await cp("index.html", "dist/index.html");
await cp("public", "dist", { recursive: true });
