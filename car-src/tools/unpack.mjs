// Unpacks the buffer views of a .glb compressed with meshopt, one after another, for finish.py: node unpack.mjs IN.glb OUT
import fs from 'fs';
import { MeshoptDecoder } from '../../lib/meshopt_decoder.module.js';
const [src, out] = process.argv.slice(2), b = fs.readFileSync(src), n = b.readUInt32LE(12), doc = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(28 + n);
await MeshoptDecoder.ready;
fs.writeFileSync(out, Buffer.concat(doc.bufferViews.map(v => {
  const e = v.extensions?.EXT_meshopt_compression, get = (at = 0, len) => bin.subarray(at, at + len);
  if (!e) return get(v.byteOffset, v.byteLength);
  const to = new Uint8Array(v.byteLength);
  MeshoptDecoder.decodeGltfBuffer(to, e.count, e.byteStride, get(e.byteOffset, e.byteLength), e.mode, e.filter);
  return to;
})));
