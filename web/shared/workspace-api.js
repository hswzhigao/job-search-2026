export async function workspaceRequest(path, method = 'GET', body, headers = {}) {
  const response = await fetch('/api/workspace' + path, {
    method,
    credentials: 'same-origin',
    cache: 'no-store',
    headers: {'X-Account-Request':'1', ...headers, ...(body && !(body instanceof Blob) ? {'Content-Type':'application/json'} : {})},
    body: body === undefined ? undefined : body instanceof Blob ? body : JSON.stringify(body),
  });
  if (response.status === 401) {
    location.replace('/account/');
    throw new Error('请先登录。');
  }
  if (response.status === 204) return null;
  const result = await response.json().catch(() => null);
  if (!response.ok) throw Object.assign(new Error(typeof result?.detail === 'string' ? result.detail : `操作未完成（HTTP ${response.status}）。`), {status:response.status});
  return result;
}
