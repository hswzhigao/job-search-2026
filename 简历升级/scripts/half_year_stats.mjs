// 近半年日志统计（2026-05-11 起）+ AI 评分相关专项探测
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
if (!cookie) throw new Error("login failed");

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

const DEPS = [
  ["lianshang", "prod-human-resources-hire-server*", "连尚"],
  ["yusheng", "prod-yusheng-hire-server-*", "语生"],
  ["fzsdp", "prod-fzsdp-hire-server-*", "盛付通"],
];

const HALF = "2026-05-11T00:00:00+08:00"; // 近半年起点
const MSTART = "2026-05-01T00:00:00+08:00"; // 月度直方图起点
const NOW = "now";

const hist = (field, extra = {}) => ({
  per_month: {
    date_histogram: { field, calendar_interval: "month", format: "yyyy-MM", min_doc_count: 0, time_zone: "+08:00" },
    aggs: extra,
  },
});

const MARKERS = {
  resumeParse: "CandidateController.analyseResumeNew",
  createCandidate: "CandidateController.createCandidate",
  batchCreate: "CandidateController.batchCreateCandidate",
  createByHM: "CandidateController.createCandidateByHiringManager",
  processSuccess: "candidateProcessSuccess",
  addInterview: "CandidateInterviewController.addInterview",
  updateInterview: "CandidateInterviewController.updateInterview",
  cancelInterview: "CandidateInterviewController.cancelInterview",
  feedbackAdd: "CandidateInterviewFeedbackController.add",
  feedbackDraft: "CandidateInterviewFeedbackController.addDraft",
  offerOps: "OfferController",
  joinConfirm: "JoinController.confirm",
  joinSendForm: "JoinController.sendForm",
  addPost: "PostInfoController.addPost",
  postStatus: "PostInfoController.updateStatus",
  addHc: "HcInfoController.addHc",
  toTalentPool: "CandidateController.toTalentPool",
  toNewPost: "CandidateController.toNewPost",
  addNote: "CandidateNoteController.addNote",
  addRoleUser: "AdminController.addRoleUser",
};

const out = { generatedAt: new Date().toISOString(), window: { halfStart: "2026-05-11", monthStart: "2026-05-01" }, deps: {} };

for (const [key, pattern, label] of DEPS) {
  const d = { label };
  console.error(`--- ${label} ---`);

  // A. 月度日志总量
  let r = await search(pattern, { size: 0, aggs: hist("@timestamp"), query: { range: { "@timestamp": { gte: MSTART, lte: NOW } } } }, `${key}-monthly`);
  d.monthlyLogs = (r?.rawResponse?.aggregations?.per_month?.buckets ?? []).map((b) => ({ month: b.key_as_string, total: b.doc_count }));
  await pace();

  // B. 月度 error 日志
  r = await search(pattern, {
    size: 0, aggs: hist("@timestamp"),
    query: { bool: { filter: [{ range: { "@timestamp": { gte: MSTART, lte: NOW } } }], must: [{ match_phrase: { message: "error" } }] } },
  }, `${key}-err`);
  d.monthlyErrors = (r?.rawResponse?.aggregations?.per_month?.buckets ?? []).map((b) => ({ month: b.key_as_string, total: b.doc_count }));
  await pace();

  // C. 业务操作月度（审计 markers）
  const filters = {};
  for (const [name, phrase] of Object.entries(MARKERS)) filters[name] = { match_phrase: { message: phrase } };
  r = await search(pattern, {
    size: 0, aggs: hist("@timestamp", { ops: { filters: { filters } } }),
    query: {
      bool: {
        filter: [{ range: { "@timestamp": { gte: MSTART, lte: NOW } } }],
        must: [{ match_phrase: { message: "调用方法[" } }],
      },
    },
  }, `${key}-ops`);
  d.businessOps = (r?.rawResponse?.aggregations?.per_month?.buckets ?? []).map((b) => ({
    month: b.key_as_string, auditTotal: b.doc_count, ops: b.ops?.buckets ?? {},
  }));
  await pace();

  // D. 审计方法全量盘点（近半年）
  r = await search(pattern, {
    runtime_mappings: { audit_method: { type: "keyword", script: { source: `def msg = params._source.message; int i = msg.indexOf('\u8c03\u7528\u65b9\u6cd5['); if (i >= 0) { int s = i + 5; int e = msg.indexOf(']', s); if (e > s) emit(msg.substring(s, e)); }` } } },
    size: 0,
    aggs: { methods: { terms: { field: "audit_method", size: 300 } } },
    query: {
      bool: {
        filter: [{ range: { "@timestamp": { gte: HALF, lte: NOW } } }],
        must: [{ match_phrase: { message: "调用方法[" } }],
      },
    },
  }, `${key}-inventory`);
  const inv = (r?.rawResponse?.aggregations?.methods?.buckets ?? []).map((b) => ({ method: b.key, count: b.doc_count }));
  d.auditMethodTop = inv.slice(0, 60);
  await pace();

  // E. 方法级月度矩阵（取次数>=3 的方法，最多 45 个）
  const active = inv.filter((m) => m.count >= 3).slice(0, 45);
  if (active.length) {
    const mf = {};
    for (const m of active) mf[m.method] = { match_phrase: { message: m.method } };
    r = await search(pattern, {
      size: 0, aggs: hist("@timestamp", { m: { filters: { filters: mf } } }),
      query: {
        bool: {
          filter: [{ range: { "@timestamp": { gte: MSTART, lte: NOW } } }],
          must: [{ match_phrase: { message: "调用方法[" } }],
        },
      },
    }, `${key}-matrix`);
    d.methodMatrix = (r?.rawResponse?.aggregations?.per_month?.buckets ?? []).map((b) => ({
      month: b.key_as_string, methods: b.m?.buckets ?? {},
    }));
  }
  await pace();

  // F. 精确活跃账号（runtime field 提取调用人）
  const CALLER_SCRIPT = `def msg = params._source.message; int i = msg.indexOf('\u8c03\u7528\u4eba['); if (i >= 0) { int s = i + 4; int e = msg.indexOf(']', s); if (e > s) emit(msg.substring(s, e)); }`;
  const callerBody = (gte, lte, withMonthly) => ({
    runtime_mappings: { caller_id: { type: "keyword", script: { source: CALLER_SCRIPT } } },
    size: 0,
    aggs: {
      distinct_callers: { cardinality: { field: "caller_id", precision_threshold: 40000 } },
      ...(withMonthly ? hist("@timestamp", { distinct_callers: { cardinality: { field: "caller_id", precision_threshold: 40000 } } }) : {}),
    },
    query: {
      bool: {
        filter: [{ range: { "@timestamp": { gte, lte } } }],
        must: [{ match_phrase: { message: "调用人[" } }],
      },
    },
  });
  r = await search(pattern, callerBody(HALF, NOW, true), `${key}-callers-half`);
  d.callersHalf = {
    distinct: r?.rawResponse?.aggregations?.distinct_callers?.value ?? null,
    monthly: Object.fromEntries((r?.rawResponse?.aggregations?.per_month?.buckets ?? []).map((b) => [b.key_as_string, b.distinct_callers?.value ?? 0])),
  };
  await pace();
  r = await search(pattern, callerBody("now-30d", NOW, false), `${key}-callers-30d`);
  d.callers30d = r?.rawResponse?.aggregations?.distinct_callers?.value ?? null;
  await pace();
  r = await search(pattern, callerBody("now-90d", NOW, false), `${key}-callers-90d`);
  d.callers90d = r?.rawResponse?.aggregations?.distinct_callers?.value ?? null;
  await pace();
  r = await search(pattern, callerBody("2026-01-01T00:00:00+08:00", NOW, false), `${key}-callers-year`);
  d.callersYear = r?.rawResponse?.aggregations?.distinct_callers?.value ?? null;
  await pace();

  // G. 专项短语月度计数
  const PHRASES = {
    autoTrigger空跑: "简历解析中",
    DB超长失败: "MysqlDataTruncation",
    LLM403分组: "当前分组",
    短信OAuth失败: "invalid_grant",
    smartScore: "smart score",
    简历匹配: "简历匹配",
    初筛: "初筛",
    推进风险: "推进风险",
    简历邮件: "简历邮件",
    收到简历: "收到简历",
    totalTokens: "total_tokens",
    promptTokens: "prompt_tokens",
    背调: "背调",
    AI摘要: "AI 摘要",
  };
  const pf = {};
  for (const [name, phrase] of Object.entries(PHRASES)) pf[name] = { match_phrase: { message: phrase } };
  r = await search(pattern, {
    size: 0, aggs: hist("@timestamp", { p: { filters: { filters: pf } } }),
    query: { range: { "@timestamp": { gte: MSTART, lte: NOW } } },
  }, `${key}-phrases`);
  d.phraseMonthly = (r?.rawResponse?.aggregations?.per_month?.buckets ?? []).map((b) => ({
    month: b.key_as_string, phrases: Object.fromEntries(Object.entries(b.p?.buckets ?? {}).map(([k, v]) => [k, v.doc_count])),
  }));
  await pace();

  // H. 样本抓取
  const sample = async (tag2, query, n) => {
    const rr = await search(pattern, { size: n, sort: [{ "@timestamp": { order: "desc" } }], _source: ["@timestamp", "message"], query }, tag2);
    return (rr?.rawResponse?.hits?.hits ?? []).map((h) => ({ ts: h._source?.["@timestamp"], msg: clean(h._source?.message).slice(0, 500) }));
  };
  d.samples = {
    smartScorePersist: await sample("smartscore", { bool: { filter: [{ range: { "@timestamp": { gte: HALF, lte: NOW } } }], must: [{ match_phrase: { message: "smart score" } }] } }, 60),
    resumeMatch: await sample("resumematch", { bool: { filter: [{ range: { "@timestamp": { gte: HALF, lte: NOW } } }], must: [{ match_phrase: { message: "简历匹配" } }] } }, 10),
    resumeEmail: await sample("resumeemail", { bool: { filter: [{ range: { "@timestamp": { gte: HALF, lte: NOW } } }], must: [{ match_phrase: { message: "简历邮件" } }] } }, 10),
    totalTokens: await sample("tokens", { bool: { filter: [{ range: { "@timestamp": { gte: HALF, lte: NOW } } }], must: [{ match_phrase: { message: "total_tokens" } }] } }, 5),
    background: await sample("background", { bool: { filter: [{ range: { "@timestamp": { gte: HALF, lte: NOW } } }], must: [{ match_phrase: { message: "背调" } }] } }, 8),
  };
  await pace();

  // I. 近 14 天按日趋势
  r = await search(pattern, {
    size: 0,
    aggs: {
      per_day: {
        date_histogram: { field: "@timestamp", calendar_interval: "day", format: "yyyy-MM-dd", min_doc_count: 0, time_zone: "+08:00" },
        aggs: { errs: { filter: { match_phrase: { message: "error" } } } },
      },
    },
    query: { range: { "@timestamp": { gte: "now-14d", lte: NOW } } },
  }, `${key}-daily14`);
  d.daily14 = (r?.rawResponse?.aggregations?.per_day?.buckets ?? []).map((b) => ({ day: b.key_as_string, total: b.doc_count, errors: b.errs?.doc_count ?? 0 }));
  await pace();

  out.deps[key] = d;
}

// J. index pattern 盘点（找开放平台/网关相关索引）
try {
  const ip = await fetch(`${BASE}/api/saved_objects/_find?type=index-pattern&per_page=300`, { headers: { "kbn-xsrf": "true", cookie } });
  const j = await ip.json();
  out.indexPatterns = (j.saved_objects ?? []).map((o) => o.attributes?.title).filter(Boolean).filter((t) => /hire|token|open|llm|ai|gateway|relay/i.test(t));
} catch (e) {
  out.indexPatterns = { error: String(e.message ?? e) };
}

console.log(JSON.stringify(out, null, 1));
