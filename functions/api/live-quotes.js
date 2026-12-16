import { CACHE_TTL_SECONDS } from "../lib/constants.mjs";
import { buildLiveQuotesPayload } from "../lib/build-response.mjs";

/** @type {Record<string, { body: string, expires: number }>} */
const memoryCache = {};

export async function onRequestGet(context) {
  const url = new URL(context.request.url);
  const inputsUrl = new URL("/data/live_quote_inputs.json", url.origin);

  let inputs;
  try {
    const res = await context.env?.ASSETS?.fetch
      ? context.env.ASSETS.fetch(inputsUrl)
      : fetch(inputsUrl);
    if (!res.ok) throw new Error("inputs missing");
    inputs = await res.json();
  } catch {
    return json({ status: "unavailable", reason: "Static portfolio inputs missing." }, 503);
  }

  const cacheKey = "live-quotes-v1";
  const now = Date.now();
  const cached = memoryCache[cacheKey];
  if (cached && cached.expires > now) {
    return cachedResponse(cached.body);
  }

  try {
    const payload = await buildLiveQuotesPayload(inputs, fetch);
    const body = JSON.stringify(payload);
    memoryCache[cacheKey] = { body, expires: now + CACHE_TTL_SECONDS * 1000 };

    const cfCache = caches.default;
    const response = cachedResponse(body);
    response.headers.set("Cache-Control", `public, max-age=${CACHE_TTL_SECONDS}`);
    context.waitUntil(cfCache.put(context.request, response.clone()));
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

function cachedResponse(body) {
  return new Response(body, {
    status: 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
    },
  });
}

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}