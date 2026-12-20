import { CACHE_TTL_SECONDS } from "../lib/constants.mjs";
import { buildLiveQuotesPayload } from "../lib/build-response.mjs";

/** @type {Record<string, { body: string, expires: number }>} */
const memoryCache = {};

export async function onRequestGet(context) {
  const cacheCtl = `public, max-age=${CACHE_TTL_SECONDS}`;

  const cfCache = caches?.default;
  if (cfCache) {
    const hit = await cfCache.match(context.request);
    if (hit) {
      const cloned = new Response(hit.body, hit);
      cloned.headers.set("Cache-Control", cacheCtl);
      return cloned;
    }
  }

  const now = Date.now();
  const memKey = "live-quotes-v1";
  const mem = memoryCache[memKey];
  if (mem && mem.expires > now) {
    return cachedResponse(mem.body, cacheCtl);
  }

  const url = new URL(context.request.url);
  const inputsUrl = new URL("/data/live_quote_inputs.json", url.origin);

  let inputs;
  try {
    const assetFetch = context.env?.ASSETS?.fetch;
    const res = assetFetch ? await assetFetch(inputsUrl) : await fetch(inputsUrl);
    if (!res.ok) throw new Error("inputs missing");
    inputs = await res.json();
  } catch {
    return json({ status: "unavailable", reason: "Static portfolio inputs missing." }, 503);
  }

  try {
    const payload = await buildLiveQuotesPayload(inputs, fetch);
    const body = JSON.stringify(payload);
    memoryCache[memKey] = { body, expires: now + CACHE_TTL_SECONDS * 1000 };

    const response = cachedResponse(body, cacheCtl);
    if (cfCache) {
      context.waitUntil(cfCache.put(context.request, response.clone()));
    }
    return response;
  } catch (err) {
    return json(
      {
        status: "unavailable",
        fetched_at: new Date().toISOString(),
        reason: String(err?.message || err),
      },
      503,
    );
  }
}

function cachedResponse(body, cacheCtl) {
  return new Response(body, {
    status: 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
      "Cache-Control": cacheCtl,
    },
  });
}

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}