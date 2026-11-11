// 各仓库 git 提交统计（按作者过滤、支持 worktree 联合去重）
import { execSync } from "node:child_process";

const REPOS_BASE = "/Users/chigo.liao/Documents/chigo/work/ai-work-codes/repos";
const API_BASE = "/Users/chigo.liao/Documents/chigo/other/AICoding/api-platform";
const FAZHI = "/Users/chigo.liao/Documents/chigo/work/codes/fazhi";

// 作者匹配：chigo / liaozg / liaozhigao / 廖志高（覆盖用户列出的全部身份）
const USER_RE = /chigo|liaozg|liaozhigao|廖/i;
// git --author 基本正则（多个 --author 是 OR 关系）
const AUTHOR_FLAGS = ["--author=chigo", "--author=liaozg", "--author=liaozhigao", "--author=廖"];

const REPO_GROUPS = [
  { key: "hire-server", label: "一选后端", paths: [`${REPOS_BASE}/yusheng/hire-server`] },
  { key: "hire-pc-fe", label: "一选前端PC", paths: [`${REPOS_BASE}/human-resources/hire-pc-fe`] },
  { key: "hire-mobile-fe", label: "一选前端移动端", paths: [`${REPOS_BASE}/human-resources/hire-mobile-fe`].filter((p) => exists(p)) },
  { key: "token-api-market", label: "开放平台(国内+海外全部worktree)", paths: [`${REPOS_BASE}/ai/token-api-market`, ...listTokenWorktrees()] },
  { key: "conferencing", label: "NextIM视频会议", paths: [`${REPOS_BASE}/nextim/conferencing`] },
  { key: "hire-cli", label: "Hire CLI", paths: [`${REPOS_BASE}/liaozhigao/hire-cli`] },
  { key: "runtime-log-analyze", label: "运行日志分析工具", paths: [`${REPOS_BASE}/liaozhigao/runtime-log-analyze`] },
  { key: "nextim-platform", label: "NextIM平台(账号/推送)", paths: [`${REPOS_BASE}/nextim/nextim-platform`, `${FAZHI}/nextim-platform`].filter((p) => exists(p)) },
  { key: "nextim-ympns", label: "NextIM消息推送", paths: [`${REPOS_BASE}/nextim/nextim-ympns`, `${FAZHI}/nextim-ympns`].filter((p) => exists(p)) },
  { key: "wenjuan", label: "问卷系统TDuckX", paths: [`${REPOS_BASE}/yusheng/wenjuan-x-platform`, `${FAZHI}/tduck-x-platform`].filter((p) => exists(p)) },
];

function exists(p) { try { execSync(`test -e '${p}'`); return true; } catch { return false; } }
function listTokenWorktrees() {
  try {
    const out = execSync(`ls -1 '${API_BASE}'`).toString().trim().split("\n")
      .filter((n) => n.startsWith("TokenHub"))
      .filter((n) => { try { execSync(`test -d '${API_BASE}/${n}'`); return true; } catch { return false; } });
    return out.map((n) => `${API_BASE}/${n}`);
  } catch { return []; }
}

function git(repoPath, args) {
  try {
    return execSync(`git -C '${repoPath}' ${args}`, { maxBuffer: 64 * 1024 * 1024, timeout: 120000 }).toString();
  } catch (e) {
    return e.stdout?.toString() ?? "";
  }
}

// 收集一个仓库（单个路径）里本人全部提交： hash, authorDate, month
function collectCommits(repoPath) {
  const raw = git(repoPath, `log --all --date=iso-local --format=%H%x01%ad%x01%an%x01%ae`);
  const map = new Map();
  for (const line of raw.split("\n")) {
    if (!line.trim()) continue;
    const [hash, date, name, email] = line.split("\x01");
    if (!hash) continue;
    if (!USER_RE.test(`${name}\x01${email}`)) continue;
    if (!map.has(hash)) {
      const d = new Date(date);
      map.set(hash, {
        hash,
        date: d.toISOString().slice(0, 10),
        month: date.slice(0, 7),
        repo: repoPath,
      });
    }
  }
  return map;
}

function shortstatFor(repoPath, hashes) {
  // 分批 show --shortstat
  const out = { commits: 0, insertions: 0, deletions: 0, files: 0 };
  const BATCH = 200;
  for (let i = 0; i < hashes.length; i += BATCH) {
    const batch = hashes.slice(i, i + BATCH);
    const raw = git(repoPath, `show --shortstat --format= --no-color ${batch.join(" ")}`);
    for (const line of raw.split("\n")) {
      const m = line.match(/(\d+) files? changed/);
      const ins = line.match(/(\d+) insertions?\(\+\)/);
      const del = line.match(/(\d+) deletions?\(-\)/);
      if (m) out.files += +m[1];
      if (ins) out.insertions += +ins[1];
      if (del) out.deletions += +del[1];
    }
  }
  out.commits = hashes.length;
  return out;
}

const HALF_START = "2026-05-11";
const result = {};
for (const group of REPO_GROUPS) {
  if (!group.paths.length) { result[group.key] = { label: group.label, missing: true }; continue; }
  const all = new Map(); // hash -> commit info (跨 worktree 去重)
  for (const p of group.paths) {
    try {
      for (const c of collectCommits(p).values()) if (!all.has(c.hash)) all.set(c.hash, c);
    } catch (e) { /* repo missing */ }
  }
  const commits = [...all.values()].sort((a, b) => a.date.localeCompare(b.date));
  const total = commits.length;
  const first = commits[0]?.date ?? null;
  const last = commits[commits.length - 1]?.date ?? null;
  const half = commits.filter((c) => c.date >= HALF_START);
  const monthly = {};
  for (const c of half) monthly[c.month] = (monthly[c.month] ?? 0) + 1;
  // 代码行：优先在第一个可用路径上算
  let stat = null;
  for (const p of group.paths) {
    try {
      const s = shortstatFor(p, commits.map((c) => c.hash));
      if (s.commits > 0) { stat = s; break; }
    } catch { /* try next */ }
  }
  result[group.key] = {
    label: group.label,
    repos: group.paths,
    totalCommits: total,
    firstCommit: first,
    lastCommit: last,
    commitsSince2026_05_11: half.length,
    monthlySince: Object.fromEntries(Object.entries(monthly).sort()),
    lineStat: stat,
  };
  console.error(`done ${group.key}: total=${total} half=${half.length}`);
}
console.log(JSON.stringify(result, null, 1));
