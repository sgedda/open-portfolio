/**
 * Decompress one or more concatenated gzip members (Workers / DecompressionStream).
 * @param {ArrayBuffer|Uint8Array} buf
 * @returns {Promise<string|null>}
 */
export async function decompressGzipBuffer(buf) {
  if (typeof DecompressionStream === "undefined") return null;
  const u8 = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
  let pos = 0;
  const parts = [];

  while (pos < u8.length - 1) {
    while (pos < u8.length - 1 && !(u8[pos] === 0x1f && u8[pos + 1] === 0x8b)) {
      pos += 1;
    }
    if (pos >= u8.length - 1) break;

    const end = await findGzipMemberEnd(u8, pos);
    if (!end) break;
    const text = await decompressExact(u8, pos, end);
    if (text == null) break;
    parts.push(text);
    pos = end;
  }

  return parts.length ? parts.join("") : null;
}

async function findGzipMemberEnd(u8, start) {
  let lo = start + 18;
  let hi = u8.length;
  let answer = null;

  while (lo <= hi) {
    const mid = Math.floor((lo + hi) / 2);
    const r = await tryDecompress(u8, start, mid);
    if (r.ok) {
      answer = mid;
      hi = mid - 1;
    } else if (r.trailing) {
      hi = mid - 1;
    } else {
      lo = mid + 1;
    }
  }
  return answer;
}

async function tryDecompress(u8, start, end) {
  if (end <= start) return { ok: false, trailing: false };
  try {
    await decompressExact(u8, start, end);
    return { ok: true, trailing: false };
  } catch (e) {
    const msg = String(e?.message || e);
    if (msg.includes("Trailing junk") || msg.includes("extra bytes")) {
      return { ok: false, trailing: true };
    }
    return { ok: false, trailing: false };
  }
}

async function decompressExact(u8, start, end) {
  const ds = new DecompressionStream("gzip");
  const stream = new Blob([u8.subarray(start, end)]).stream().pipeThrough(ds);
  return await new Response(stream).text();
}