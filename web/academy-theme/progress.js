function learningPathProgress(id, total, path, unit) {
  let completed = 0;
  let resume = "";
  try {
    const stored = JSON.parse(localStorage.getItem("jobsearch:learning-progress:" + id));
    if (Number.isInteger(stored?.completed) && stored.completed >= 0 && stored.completed <= total) completed = stored.completed;
    if (/^#[a-z0-9-]{1,40}$/.test(stored?.resume || "")) resume = stored.resume;
  } catch {}
  const label = completed === total ? "查看验收" : resume ? "继续学习" : "进入课程";
  return `<progress value="${completed}" max="${total}" aria-label="已通过">${completed}/${total}</progress>
    <small>${completed} / ${total} ${unit}</small><a href="${path}${resume}">${label}</a>`;
}
