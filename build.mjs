// Bundles @meshtastic/core + transport-web-serial into a single browser ESM
// file (static/vendor/meshtastic.js), aliasing the node builtins that core
// pulls in (os/path/util) to small browser shims. This avoids esm.sh's
// incomplete node polyfill that crashed on util.types.isNativeError.
import * as esbuild from "esbuild";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.dirname(fileURLToPath(import.meta.url));
const shim = (f) => path.join(root, "src/shims", f);

await esbuild.build({
  entryPoints: [path.join(root, "src/meshtastic-entry.js")],
  bundle: true,
  format: "esm",
  platform: "browser",
  target: "es2022",
  minify: true,
  outfile: path.join(root, "static/vendor/meshtastic.js"),
  alias: {
    os: shim("os.js"),
    path: shim("path.js"),
    util: shim("util.js"),
  },
  inject: [shim("process.js"), shim("buffer.js")],
  define: { global: "globalThis" },
});

console.log("built static/vendor/meshtastic.js");
