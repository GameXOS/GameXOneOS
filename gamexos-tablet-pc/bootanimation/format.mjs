/* Minimal deterministic PNG and STORE ZIP encoders, no third-party assets or dependencies. */
import { deflateSync } from 'node:zlib';
const crcTable = Uint32Array.from({ length: 256 }, (_, i) => {
  let c = i;
  for (let n = 0; n < 8; n++) c = (c >>> 1) ^ ((c & 1) ? 0xedb88320 : 0);
  return c >>> 0;
});
export function crc32(bytes) {
  let c = 0xffffffff;
  for (const b of bytes) c = (c >>> 8) ^ crcTable[(c ^ b) & 255];
  return (c ^ 0xffffffff) >>> 0;
}
function pngChunk(type, data) {
  const t = Buffer.from(type, 'ascii'), h = Buffer.alloc(8), crc = Buffer.alloc(4);
  h.writeUInt32BE(data.length, 0); t.copy(h, 4);
  crc.writeUInt32BE(crc32(Buffer.concat([t, data])));
  return Buffer.concat([h, data, crc]);
}
export function pngRgb(width, height, pixels) {
  const stride = width * 3;
  if (pixels.length !== stride * height) throw Error('bad pixel buffer');
  // PNG filter 1 (Sub) produces compact smooth-gradient frames.
  const raw = Buffer.alloc((stride + 1) * height);
  for (let y = 0; y < height; y++) {
    const start = y * (stride + 1), src = y * stride;
    raw[start] = 1;
    for (let x = 0; x < stride; x++) raw[start + x + 1] = (pixels[src + x] - (x >= 3 ? pixels[src + x - 3] : 0)) & 255;
  }
  const hdr = Buffer.alloc(13);
  hdr.writeUInt32BE(width, 0); hdr.writeUInt32BE(height, 4); hdr[8] = 8; hdr[9] = 2;
  return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]), pngChunk('IHDR', hdr), pngChunk('IDAT', deflateSync(raw, {level: 5})), pngChunk('IEND', Buffer.alloc(0))]);
}
export function zipStore(entries) {
  const local = [], central = [];
  let offset = 0, size = 0;
  for (const [name, payload] of entries) {
    const n = Buffer.from(name, 'ascii'), data = Buffer.from(payload), crc = crc32(data);
    const l = Buffer.alloc(30), c = Buffer.alloc(46);
    l.writeUInt32LE(0x04034b50, 0); l.writeUInt16LE(20, 4); l.writeUInt16LE(33, 12); // DOS date 1980-01-01
    l.writeUInt32LE(crc, 14); l.writeUInt32LE(data.length, 18); l.writeUInt32LE(data.length, 22); l.writeUInt16LE(n.length, 26);
    c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(20, 4); c.writeUInt16LE(20, 6); c.writeUInt16LE(33, 14);
    c.writeUInt32LE(crc, 16); c.writeUInt32LE(data.length, 20); c.writeUInt32LE(data.length, 24); c.writeUInt16LE(n.length, 28); c.writeUInt32LE(offset, 42);
    local.push(l, n, data); central.push(c,n); offset += l.length+n.length+data.length; size += c.length+n.length;
  }
  if (entries.length > 65535 || offset+size > 0xffffffff) throw Error('ZIP32 limits exceeded');
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50); end.writeUInt16LE(entries.length, 8); end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(size, 12); end.writeUInt32LE(offset, 16);
  return Buffer.concat([...local, ...central, end]);
}
