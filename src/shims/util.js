// Browser shim for node:util — covers what @meshtastic/core's logger uses:
// formatWithOptions() and types (esp. types.isNativeError). Any unknown
// types.isX predicate falls back to () => false so nothing throws.

function safeStr(v) {
  if (typeof v === "string") return v;
  try {
    return typeof v === "object" ? JSON.stringify(v) : String(v);
  } catch {
    return String(v);
  }
}

export function format(...args) {
  if (args.length === 0) return "";
  let i = 1;
  let str = "";
  if (typeof args[0] === "string") {
    str = args[0].replace(/%[sdifjoOc%]/g, (m) => {
      if (m === "%%") return "%";
      if (i >= args.length) return m;
      const a = args[i++];
      switch (m) {
        case "%s": return typeof a === "object" ? safeStr(a) : String(a);
        case "%d":
        case "%i": return String(parseInt(a, 10));
        case "%f": return String(parseFloat(a));
        case "%j":
        case "%o":
        case "%O": return safeStr(a);
        case "%c": return "";
        default: return m;
      }
    });
  } else {
    i = 0;
  }
  for (; i < args.length; i++) {
    str += (str ? " " : "") + safeStr(args[i]);
  }
  return str;
}

export function formatWithOptions(_inspectOptions, ...args) {
  return format(...args);
}

export function inspect(v) {
  return safeStr(v);
}

const knownTypes = {
  isNativeError: (v) => v instanceof Error,
  isDate: (v) => v instanceof Date,
  isRegExp: (v) => v instanceof RegExp,
  isMap: (v) => v instanceof Map,
  isSet: (v) => v instanceof Set,
  isWeakMap: (v) => v instanceof WeakMap,
  isWeakSet: (v) => v instanceof WeakSet,
  isPromise: (v) => !!v && typeof v.then === "function",
  isAsyncFunction: (v) =>
    typeof v === "function" && v.constructor && v.constructor.name === "AsyncFunction",
  isArrayBuffer: (v) => v instanceof ArrayBuffer,
  isDataView: (v) => v instanceof DataView,
  isTypedArray: (v) => ArrayBuffer.isView(v) && !(v instanceof DataView),
};

export const types = new Proxy(knownTypes, {
  get: (t, k) => (k in t ? t[k] : () => false),
});

export default { format, formatWithOptions, inspect, types };
