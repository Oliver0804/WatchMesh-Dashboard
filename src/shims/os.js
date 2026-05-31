// Browser shim for node:os — @meshtastic/core only uses hostname().
export function hostname() {
  return "browser";
}
export default { hostname };
