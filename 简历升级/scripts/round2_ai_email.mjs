// 第二轮：AI 评分耗时/分数分布、背调 AI 耗时/token、11月日志构成、邮箱同步、开放平台生产调用量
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
const HALF = "2026-05-11T00:00:00+08:00";
const clean = (m) => (m ?? "").replace(/\u001b\[[0-9;]*m/g, "").replace(/\s+/g, " ");
const hits = (r) => (r?.rawResponse?.hits?.hits ?? []).map((h) => ({ ts: h._source?.["@timestamp"], msg: clean(h._source?.message).slice(0, 900) }));
const months = (r) => Object.fromEntries((r?.rawResponse?.aggregations?.per_month?.buckets ?? []).map((b) => [b.key_as_string, b.doc_count]));
const hist = () => ({ per_month: { date_histogram: { field: "@timestamp", calendar_interval: "month", format: "yyyy-MM", min_doc_count: 0, time_zone: "+08:00" } } });

const out = {};

// 1) AI 评分：全量流水（连尚+语生，近半年）
out.smartScore = {};
for (const [key, pattern] of [["lianshang", "prod-human-resources-hire-server*"], ["yusheng", "prod-yusheng-hire-server-*"]]) {
  const s = {};
  for (const [name, phrase] of [["first", "smart score first_pass generated"], ["second", "smart score second_pass generated"], ["persisted", "candidate smart score persisted"]]) {
    const r = await search(pattern, {
      size: 2000, sort: [{ "@timestamp": { order: "asc" } }], _source: ["@timestamp", "message"],
      query: { bool: { filter: [{ range: { "@timestamp": { gte: HALF } } }], must: [{ match_phrase: { message: phrase } }] } },
    }, `${key}-score-${name}`);
    s[name] = hits(r);
    await pace();
    const mc = await search(pattern, { size: 0, aggs: hist(), query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: phrase } }] } } }, `${key}-score-${name}-m`);
    s[`${name}Monthly`] = months(mc);
    await pace();
  }
  out.smartScore[key] = s;
}

// 2) 背调 AI 调用（start/success）
out.backgroundAi = {};
for (const [key, pattern] of [["lianshang", "prod-human-resources-hire-server*"], ["yusheng", "prod-yusheng-hire-server-*"]]) {
  const s = {};
  for (const [name, phrase] of [["start", "background questionnaire ai request start"], ["success", "background questionnaire ai request success"], ["fail", "background questionnaire ai request fail"]]) {
    const r = await search(pattern, {
      size: 2000, sort: [{ "@timestamp": { order: "asc" } }], _source: ["@timestamp", "message"],
      query: { bool: { filter: [{ range: { "@timestamp": { gte: HALF } } }], must: [{ match_phrase: { message: phrase } }] } },
    }, `${key}-bg-${name}`);
    s[name] = hits(r);
    await pace();
    const mc = await search(pattern, { size: 0, aggs: hist(), query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: phrase } }] } } }, `${key}-bg-${name}-m`);
    s[`${name}Monthly`] = months(mc);
    await pace();
  }
  out.backgroundAi[key] = s;
}

// 3) 11月日志构成（抽样归因）
out.novComposition = {};
for (const [key, pattern] of [["lianshang", "prod-human-resources-hire-server*"], ["fzsdp", "prod-fzsdp-hire-server-*"]]) {
  const r = await search(pattern, {
    size: 400, sort: [{ "@timestamp": { order: "desc" } }], _source: ["@timestamp", "message"],
    query: { range: { "@timestamp": { gte: "2026-11-01T00:00:00+08:00" } } },
  }, `${key}-nov`);
  const cats = {};
  for (const h of hits(r)) {
    const m = h.msg.match(/([\w.$]+)\s*:/);
    const logger = (h.msg.match(/---\s*\[[^\]]*\]\s*\[?([\w.$]+)/) ?? [])[1] ?? (h.msg.match(/(?:^|\s)([\w]+\.[\w.]+)\s*:/) ?? [])[1] ?? "?";
    const parts = (logger || "?").split(".");
    const short = parts.slice(-2).join(".");
    cats[short] = (cats[short] ?? 0) + 1;
  }
  out.novComposition[key] = { top: Object.entries(cats).sort((a, b) => b[1] - a[1]).slice(0, 12), sample: hits(r).slice(0, 5) };
  await pace();
}

// 4) 邮箱同步服务（语生）
try {
  const r = await search("prod-yusheng-email-sync-service-*", { size: 0, aggs: hist(), query: { range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } } }, "emailsync-monthly");
  out.emailSync = { yushengMonthly: months(r) };
  await pace();
  const s = await search("prod-yusheng-email-sync-service-*", {
    size: 15, sort: [{ "@timestamp": { order: "desc" } }], _source: ["@timestamp", "message"],
    query: { bool: { filter: [{ range: { "@timestamp": { gte: HALF } } }], must: [{ match_phrase: { message: "简历" } }] } },
  }, "emailsync-resume");
  out.emailSync.yushengResumeSamples = hits(s);
} catch (e) { out.emailSync = { error: String(e.message ?? e) }; }

// 4b) 连尚邮箱/邮件类索引探测
out.emailProbe = {};
for (const p of ["prod-human-resources-email*", "prod-lianshang-email*", "prod-email-*"]) {
  try {
    const r = await search(p, { size: 1, sort: [{ "@timestamp": { order: "desc" } }], _source: ["@timestamp", "message"], query: { range: { "@timestamp": { gte: HALF } } } });
    out.emailProbe[p] = { total: r?.rawResponse?.hits?.total ?? 0, sample: hits(r).slice(0, 2) };
  } catch (e) { out.emailProbe[p] = { error: String(e.message ?? e).slice(0, 100) }; }
  await pace();
}

// 5) 开放平台生产日志 prod-ai-next-api*
try {
  const r = await search("prod-ai-next-api*", { size: 0, aggs: hist(), query: { range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } } }, "nextapi-monthly");
  out.nextApi = { monthly: months(r) };
  await pace();
  const er = await search("prod-ai-next-api*", {
    size: 0, aggs: hist(),
    query: { bool: { filter: [{ range: { "@timestamp": { gte: "2026-01-01T00:00:00+08:00" } } }], must: [{ match_phrase: { message: "error" } }] } },
  }, "nextapi-err");
  out.nextApi.errorMonthly = months(er);
  await pace();
  const s = await search("prod-ai-next-api*", { size: 8, sort: [{ "@timestamp": { order: "desc" } }], _source: ["@timestamp", "message"] }, "nextapi-sample");
  out.nextApi.samples = hits(s);
  const minmax = await search("prod-ai-next-api*", { size: 0, aggs: { mn: { min: { field: "@timestamp" } }, mx: { max: { field: "@timestamp" } } } }, "nextapi-range");
  out.nextApi.range = {
    min: minmax?.rawResponse?.aggregations?.mn?.value, max: minmax?.rawResponse?.aggregations?.mx?.value,
  };
} catch (e) { out.nextApi = { error: String(e.message ?? e).slice(0, 200) }; }

console.log(JSON.stringify(out, null, 1));
