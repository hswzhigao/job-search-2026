export async function learningScope() {
  try {
    const response = await fetch('/api/account/me', {cache:'no-store'});
    if (response.ok) {
      const {id} = await response.json();
      if (id) return id;
    }
  } catch {}
  if (['localhost','127.0.0.1','[::1]'].includes(location.hostname)) return 'local';
  location.replace('/account/');
  throw new Error('Sign-in required');
}
