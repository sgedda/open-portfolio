import {
  CACHE_TTL_SECONDS,
  LIVE_QUOTES_CACHE_VERSION,
} from "../lib/constants.mjs";
import { buildLiveQuotesPayload } from "../lib/build-response.mjs";
import { liveQuotesPayloadIsComplete } from "../lib/live-quotes-validate.mjs";
import { createSubrequestCounter } from "../lib/subrequest-fetch.mjs";
import bundledInputs from "../data/live_quote_inputs.bundled.mjs";

/** @type {Record<string, { body: string, expires: number }>} */
const memoryCache = {};

function workersCacheRequest(origin) {
  return new Request(
    `${origin}/api/live-quotes?__cache_v=${LIVE_QUOTES_CACHE_VERSION}`,
    { method: "GET" },
  );
}

export async function onRequestGet(context) {
  const cacheCtl = `public, max-age=${CACHE_TTL_SECONDS}`;
  const origin = new URL(context.request.url).origin;
  const cacheLookup = workersCacheRequest(origin);

  const cfCache = caches?.default;
  if (cfCache) {
    const hit = await cfCache.match(cacheLookup);
    if (hit) {
      const cloned = new Response(hit.body, hit);
      cloned.headers.set("Cache-Control", cacheCtl);
      return cloned;
    }
  }

  const now = Date.now();
  const memKey = `live-quotes-${LIVE_QUOTES_CACHE_VERSION}`;
  const mem = memoryCache[memKey];
  if (mem && mem.expires > now) {
    return cachedResponse(mem.body, cacheCtl);
  }

  const url = new URL(context.request.url);
  url.pathname = "/data/live_quote_inputs.json";
  url.search = "";
  url.hash = "";

  let inputs;
  const counter = createSubrequestCounter(fetch);
  try {
    const inputsRequest = new Request(url.toString(), { method: "GET" });
    const assetFetch = context.env?.ASSETS?.fetch;
    let res;
    if (assetFetch) {
      counter.noteSubrequest();
      res = await assetFetch(inputsRequest);
    }
    const resJsonOk = (r) =>
      r?.ok && (r.headers.get("content-type") || "").includes("application/json");
    if (!resJsonOk(res)) {
      res = await counter(inputsRequest);
    }
    if (resJsonOk(res)) {
      inputs = await res.json();
    } else {
      inputs = bundledInputs;
    }
  } catch {
    inputs = bundledInputs;
  }
  if (!inputs?.positions) {
    return json({ status: "unavailable", reason: "Static portfolio inputs missing." }, 503);
  }

  try {
    const payload = await buildLiveQuotesPayload(inputs, counter, { counter });
    if (payload.status === "unavailable" || !liveQuotesPayloadIsComplete(payload)) {
      const out =
        payload.status === "unavailable"
          ? payload
          : {
              ...payload,
              status: "unavailable",
              reason:
                payload.reason ||
                "Live delayed prices incomplete for permitted Xetra holdings.",
              label: "Live prices unavailable",
            };
      return json(out, 503);
    }

    const body = JSON.stringify(payload);
    memoryCache[memKey] = { body, expires: now + CACHE_TTL_SECONDS * 1000 };

    const response = cachedResponse(body, cacheCtl);
    if (cfCache) {
      context.waitUntil(cfCache.put(cacheLookup, response.clone()));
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