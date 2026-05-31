// Browser shim injected for the global `process` reference pulled in by
// @meshtastic/core's logger. Exported as `process` so esbuild's `inject`
// can replace the global identifier.
export const process = {
  env: { NODE_ENV: "production" },
  argv: [],
  platform: "browser",
  version: "",
  versions: {},
  nextTick: (fn, ...args) => queueMicrotask(() => fn(...args)),
  stdout: { write: () => true, isTTY: false },
  stderr: { write: () => true, isTTY: false },
  cwd: () => "/",
  on: () => {},
  once: () => {},
  off: () => {},
  emit: () => false,
};
