// One handoff per account and resume in this tab. Never put the JD or CV text in a URL.
const key = (user, id) => 'jobsearch:match-brief:' + user + ':' + id;

export function storeBrief(user, report, provider) {
  try {
    const token = crypto.randomUUID();
    const {jd, score, resume_revision:revision, edits, interview_topics:topics} = report;
    sessionStorage.setItem(key(user, report.resume_id), JSON.stringify({token, jd, provider, revision, edits, topics, score}));
    return token;
  } catch { return ''; }
}

export function loadBrief(user, id, token) {
  if (!user || !id || !token) return null;
  try {
    const data = JSON.parse(sessionStorage.getItem(key(user, id)));
    return data?.token === token && typeof data.jd === 'string' && Number.isInteger(data.revision)
      && Array.isArray(data.edits) && Array.isArray(data.topics) ? data : null;
  } catch { return null; }
}

export function clearBriefs() {
  try {
    for (const key of Object.keys(sessionStorage)) {
      if (key.startsWith('jobsearch:match-brief:') || key.startsWith('jobsearch:match-jd:')) sessionStorage.removeItem(key);
    }
  } catch { /* Storage may be disabled. */ }
}
