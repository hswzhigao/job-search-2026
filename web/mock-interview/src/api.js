export const prefix = 'jobprep:v1:';
export const interviewPath = '/interviews';
export const legacy = location.pathname.startsWith('/legacy-mock-interview/');

export function read(storage, key) {
  try { return storage.getItem(key) || ''; } catch { return ''; }
}

export function write(storage, key, value) {
  try {
    if (value) storage.setItem(key, value);
    else storage.removeItem(key);
  } catch {}
}

export function loadConnection() {
  if (!legacy) return {base: '/api/workspace', token: ''};
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
  const defaultBase = local && !import.meta.env.DEV ? 'http://127.0.0.1:8501/api' : new URL('/api', location.origin).href;
  let token = '';
  try { token = JSON.parse(read(localStorage, prefix + 'auth')).token || ''; } catch {}
  return {base: read(localStorage, prefix + 'api') || defaultBase, token};
}

export async function request(connection, path, body, {audio = false, signal} = {}) {
  const attachment = body instanceof Blob;
  const response = await fetch(connection.base + path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: {
      ...(legacy ? {'X-Token': connection.token} : {'X-Account-Request': '1'}),
      ...(body === undefined ? {} : {'Content-Type': attachment ? body.type : 'application/json'}),
    },
    body: body === undefined ? undefined : attachment ? body : JSON.stringify(body),
    signal,
    credentials: 'same-origin',
    cache: 'no-store',
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    if (!legacy && response.status === 401) location.replace('/account/');
    const message = response.status === 401 ? (legacy ? '访问令牌无效，请检查服务器连接。' : '请先登录。') :
      typeof data?.detail === 'string' ? data.detail : `请求失败（HTTP ${response.status}）`;
    throw Object.assign(new Error(message), {status: response.status});
  }
  return audio ? response.blob() : response.json();
}

const attachmentTypes = {pdf:'application/pdf', png:'image/png', jpg:'image/jpeg', jpeg:'image/jpeg', webp:'image/webp'};
export const acceptedFiles = '.txt,.md,.pdf,.png,.jpg,.jpeg,.webp';
export const materialLimits = {jd:20000, resume:30000};

export async function extractAttachment(file, limit, connection) {
  const extension = file.name.split('.').at(-1).toLowerCase();
  if (extension === 'txt' || extension === 'md') {
    if (file.size > limit * 4 + 3) throw new Error(`文件超出 ${limit} 字限制。`);
    return new TextDecoder('utf-8', {fatal: true}).decode(await file.arrayBuffer()).trim();
  }
  const contentType = attachmentTypes[extension] || file.type;
  if (!Object.values(attachmentTypes).includes(contentType)) throw new Error('仅支持 PDF、PNG、JPEG、WebP、TXT 和 MD。');
  if (file.size > 10 * 1024 * 1024) throw new Error('每个附件最大 10 MB。');
  if (legacy && !connection.token) throw new Error('请先连接服务器并填写 API 令牌。');
  const result = await request(connection, interviewPath + '/materials/extract', file.slice(0, file.size, contentType));
  return result.text.trim();
}

export function clipboardImages(event) {
  return [...(event.clipboardData?.items || [])]
    .filter((item) => item.kind === 'file' && item.type.startsWith('image/'))
    .map((item) => item.getAsFile()).filter(Boolean);
}
