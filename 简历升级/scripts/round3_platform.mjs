// 第三轮：邮箱收简历、API 请求量、开放平台计费流水聚合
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
const pace = () => sleep(1100);
const clean = (m) => (m ?? "").replace(/\u001b\[[0-9;]*m/g, "").replace(/\s+/g, " ");
const hits = (r) => (r?.rawResponse?.hits?.hits ?? []).map((h) => ({ ts: h._source?.["@timestamp"], msg: clean(h._source?.message).slice(0, 600) }));
const months = (r) => Object.fromEntries((r?.rawResponse?.aggregations?.per_month?.buckets ?? []).map((b) => [b.key_as_string, b.doc_count]));
const days = (r) => Object.fromEntries((r?.rawResponse?.aggregations?.per_day?.buckets ?? []).map((b) => [b.key_as_string, b.doc_count]));
const hist = () => ({ per_month: { date_histogram: { field: "@timestamp", calendar_interval: "month", format: "yyyy-MM", min_doc_count: 0, time_zone: "+08:00" } } });
const dayHist = () => ({ per_day: { date_histogram: { field: "@timestamp", calendar_interval: "day", format: "yyyy-MM-dd", min_doc_count: 0, time_zone: "+08:00" } } });

const out = {};

// A. 邮箱收简历
out.emailResume = {};
for (const [key, pattern] of [["lianshang", "prod-human-resources-hire-server*"], ["yusheng", "prod-yusheng-hire-server-*"]]) {
  const s = {};
  const r = await search(pattern, {
    size: 20, sort: [{ "@timestamp": { order: "desc" } }], _source: ["@timestamp", "message"],
    query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: "generate candidate from email" } }] } },
  }, `${key}-emailres-sample`);
  s.samples = hits(r);
  await pace();
  for (const [name, phrase] of [["processMailbox", "generate candidate from email process mailbox"], ["configLoaded", "generate candidate from email mailbox config"], ["saved", "generate candidate from email saved"], ["created", "created candidate from email"], ["newCandidate", "generate candidate from email new candidate"]]) {
    const rc = await search(pattern, {
      size: 0, aggs: hist(),
      query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: phrase } }] } },
    }, `${key}-emailres-${name}`);
    s[name] = months(rc);
    await pace();
  }
  out.emailResume[key] = s;
}

// B. API 请求量（TenantApiValidateFilter 访问日志，11/4 起新增）
out.apiTraffic = {};
for (const [key, pattern] of [["lianshang", "prod-human-resources-hire-server*"], ["yusheng", "prod-yusheng-hire-server-*"]]) {
  const r = await search(pattern, {
    size: 0, aggs: dayHist(),
    query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-10-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: "tenant context resolved" } }] } },
  }, `${key}-traffic`);
  out.apiTraffic[key] = { daily: days(r) };
  await pace();
  // smartScore 页访问（AI 评分功能使用代理指标）
  const sm = await search(pattern, {
    size: 0, aggs: hist(),
    query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: "candidate/smartScore" } }] } },
  }, `${key}-smartpage`);
  out.apiTraffic[key].smartScoreUriMonthly = months(sm);
  await pace();
}

// C. 开放平台计费流水聚合（prod-ai-next-api*）
const P = "prod-ai-next-api*";
const nextapi = {};

// C1. 计费请求数（record consume log）
let r = await search(P, {
  size: 0, aggs: hist(),
  query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: "record consume log" } }] } },
}, "nextapi-consume");
nextapi.consumeMonthly = months(r);
await pace();

// C2. 近90天 runtime 聚合: 用户数 / token / quota / 模型分布
const RF = {
  userId: `def msg = params._source.message; int i = msg.indexOf('userId='); if (i >= 0) { int s = i + 7; int e = s; while (e < msg.length() && Character.isDigit(msg.charAt(e))) e++; if (e > s) emit(msg.substring(s, e)); }`,
  promptTokens: `def msg = params._source.message; int i = msg.indexOf('promptTokens='); if (i >= 0) { int s = i + 13; int e = s; while (e < msg.length() && Character.isDigit(msg.charAt(e))) e++; if (e > s) emit(Long.parseLong(msg.substring(s, e))); }`,
  completionTokens: `def msg = params._source.message; int i = msg.indexOf('completionTokens='); if (i >= 0) { int s = i + 17; int e = s; while (e < msg.length() && Character.isDigit(msg.charAt(e))) e++; if (e > s) emit(Long.parseLong(msg.substring(s, e))); }`,
  quota: `def msg = params._source.message; int i = msg.indexOf(' quota='); if (i >= 0) { int s = i + 7; int e = s; boolean neg = false; if (e < msg.length() && msg.charAt(e) == '-') { neg = true; e++; } while (e < msg.length() && Character.isDigit(msg.charAt(e))) e++; if (e > s) { long v = Long.parseLong(msg.substring(neg ? s + 1 : s, e)); emit(neg ? -v : v); } }`,
  model: `def msg = params._source.message; int i = msg.indexOf('modelName='); if (i >= 0) { int s = i + 10; int e = msg.indexOf(',', s); if (e < 0) e = msg.length(); if (e > s) emit(msg.substring(s, e).trim()); }`,
};
const agg90 = {
  runtime_mappings: Object.fromEntries(Object.entries(RF).map(([k, src]) => [k, k === "model" || k === "userId" ? { type: "keyword", script: { source: src } } : { type: "long", script: { source: src } }])),
  size: 0,
  aggs: {
    users: { cardinality: { field: "userId", precision_threshold: 3000 } },
    userTop: { terms: { field: "userId", size: 12 } },
    models: { terms: { field: "model", size: 15 } },
    promptSum: { sum: { field: "promptTokens" } },
    completionSum: { sum: { field: "completionTokens" } },
    quotaSum: { sum: { field: "quota" } },
    consumeCount: { filter: { match_phrase: { message: "record consume log" } } },
  },
  query: { range: { "@timestamp": { gte: "now-90d", lte: "now" } } },
};
r = await search(P, agg90, "nextapi-agg90");
const a = r?.rawResponse?.aggregations;
nextapi.last90d = {
  users: a?.users?.value, userTop: (a?.userTop?.buckets ?? []).map((b) => ({ id: b.key, count: b.doc_count })),
  models: (a?.models?.buckets ?? []).map((b) => ({ model: b.key, count: b.doc_count })),
  promptTokens: a?.promptSum?.value, completionTokens: a?.completionSum?.value,
  quotaSum: a?.quotaSum?.value, consumeCount: a?.consumeCount?.doc_count,
};
await pace();

// C3. chat/completions 调用量（按月）
r = await search(P, {
  size: 0, aggs: hist(),
  query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: "/v1/chat/completions" } }] } },
}, "nextapi-chat");
nextapi.chatMonthly = months(r);
await pace();

// C4. 全年 GIN 请求行计数（200 状态）
r = await search(P, {
  size: 0, aggs: hist(),
  query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: "| 200 |" } }] } },
}, "nextapi-200");
nextapi.success200Monthly = months(r);
await pace();

// C5. 充值/支付相关（平台商业化行为）
for (const [name, phrase] of [["alipay", "支付宝"], ["wechatPay", "微信"], ["recharge", "充值"]]) {
  const rc = await search(P, {
    size: 0, aggs: hist(),
    query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-09-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: phrase } }] } },
  }, `nextapi-${name}`);
  nextapi[`${name}Monthly`] = months(rc);
  await pace();
}

out.nextapi = nextapi;
console.log(JSON.stringify(out, null, 1));
