// Browser shim injected for the global `Buffer` reference in
// @meshtastic/core's logger (only Buffer.isBuffer is used on the log path).
// Exported as `Buffer` so esbuild's `inject` replaces the global identifier.
export const Buffer = {
  isBuffer: () => false,
  from: (value, encoding) => {
    if (typeof value === "string") return new TextEncoder().encode(value);
    return new Uint8Array(value);
  },
  alloc: (n) => new Uint8Array(n),
};
