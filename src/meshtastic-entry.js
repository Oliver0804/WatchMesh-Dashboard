// Bundle entry: re-export only what the dashboard needs. esbuild with
// --platform=browser resolves tslog's *browser* build, so the node-only
// util.types.isNativeError path (which breaks under esm.sh's polyfill) is
// never pulled in.
export { MeshDevice } from "@meshtastic/core";
export { TransportWebSerial } from "@meshtastic/transport-web-serial";
