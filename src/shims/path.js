// Browser shim for node:path — @meshtastic/core only uses normalize().
export function normalize(p) {
  const isAbs = p.startsWith("/");
  const out = [];
  for (const seg of p.split("/")) {
    if (seg === "" || seg === ".") continue;
    if (seg === "..") {
      if (out.length && out[out.length - 1] !== "..") out.pop();
      else if (!isAbs) out.push("..");
    } else {
      out.push(seg);
    }
  }
  let res = out.join("/");
  if (isAbs) res = "/" + res;
  return res || (isAbs ? "/" : ".");
}
export default { normalize };
