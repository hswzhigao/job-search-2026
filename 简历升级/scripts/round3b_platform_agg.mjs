// 开放平台计费流水聚合（缩小扫描范围版）
const BASE = "https://kibana.bfbops.com";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const login = await fetch(`${BASE}/internal/security/login`, {
  method: "POST",
  headers: { "content-type": "application/json", "kbn-xsrf": "true" },
  body: JSON.stringify({
    providerType: "basic", providerName: "basic",
    currentURL: `${BASE}/login`,
    params: { username: process.env.KIBANA_USER, password: process.env.KIBANA_PASS },
  }),
});
const cookie = (login.headers.getSetCookie?.() ?? []).find((c) => c.startsWith("sid="))?.split(";")[0];

async function search(pattern, body, tag) {
  for (let i = 0; i < 3; i++) {
    try {
      const out = await fetch(`${BASE}/internal/search/es`, {
        method: "POST",
        headers: { "content-type": "application/json", "kbn-xsrf": "true", cookie },
        body: JSON.stringify({ params: { index: pattern, body } }),
      });
      const text = await out.text();
      if (!out.ok) throw new Error(`${out.status}: ${text.slice(0, 150)}`);
      return JSON.parse(text);
    } catch (e) {
      console.error(`RETRY ${tag} #${i + 1}: ${e.message.slice(0, 120)}`);
      await sleep(3000);
    }
  }
  return null;
}
const P = "prod-ai-next-api*";
const out = {};

const RF = {
  userId: `def msg = params._source.message; int i = msg.indexOf('userId='); if (i >= 0) { int s = i + 7; int e = s; while (e < msg.length() && Character.isDigit(msg.charAt(e))) e++; if (e > s) emit(msg.substring(s, e)); }`,
  promptTokens: `def msg = params._source.message; int i = msg.indexOf('promptTokens='); if (i >= 0) { int s = i + 13; int e = s; while (e < msg.length() && Character.isDigit(msg.charAt(e))) e++; if (e > s) emit(Long.parseLong(msg.substring(s, e))); }`,
  completionTokens: `def msg = params._source.message; int i = msg.indexOf('completionTokens='); if (i >= 0) { int s = i + 17; int e = s; while (e < msg.length() && Character.isDigit(msg.charAt(e))) e++; if (e > s) emit(Long.parseLong(msg.substring(s, e))); }`,
  quota: `def msg = params._source.message; int i = msg.indexOf(' quota='); if (i >= 0) { int s = i + 7; int e = s; boolean neg = false; if (e < msg.length() && msg.charAt(e) == '-') { neg = true; e++; } while (e < msg.length() && Character.isDigit(msg.charAt(e))) e++; if (e > s) { long v = Long.parseLong(msg.substring(neg ? s + 1 : s, e)); emit(neg ? -v : v); } }`,
  model: `def msg = params._source.message; int i = msg.indexOf('modelName='); if (i >= 0) { int s = i + 10; int e = msg.indexOf(',', s); if (e < 0) e = msg.length(); if (e > s) emit(msg.substring(s, e).trim()); }`,
};
const mk = (gte) => ({
  runtime_mappings: Object.fromEntries(Object.entries(RF).map(([k, src]) => [k, k === "model" || k === "userId" ? { type: "keyword", script: { source: src } } : { type: "long", script: { source: src } }])),
  size: 0,
  aggs: {
    users: { cardinality: { field: "userId", precision_threshold: 3000 } },
    userTop: { terms: { field: "userId", size: 12 } },
    models: { terms: { field: "model", size: 15 } },
    promptSum: { sum: { field: "promptTokens" } },
    completionSum: { sum: { field: "completionTokens" } },
    quotaSum: { sum: { field: "quota" } },
    quotaStats: { stats: { field: "quota" } },
  },
  query: {
    bool: {
      filter: [{ range: { "@timestamp": { gte } } }],
      must: [{ match_phrase: { message: "record consume log" } }],
    },
  },
});

for (const [key, gte] of [["last90d", "now-90d"], ["last30d", "now-30d"], ["last7d", "now-7d"]]) {
  const r = await search(P, mk(gte), key);
  const a = r?.rawResponse?.aggregations;
  out[key] = a ? {
    consumeCount: a.userTop ? undefined : undefined,
    users: a.users?.value,
    userTop: (a.userTop?.buckets ?? []).map((b) => ({ id: b.key, count: b.doc_count })),
    models: (a.models?.buckets ?? []).map((b) => ({ model: b.key, count: b.doc_count })),
    promptTokens: a.promptSum?.value,
    completionTokens: a.completionSum?.value,
    quotaSum: a.quotaSum?.value,
    quotaStats: a.quotaStats,
  } : { failed: true };
  console.error(`done ${key}`);
  await sleep(1200);
}
console.log(JSON.stringify(out, null, 1));
