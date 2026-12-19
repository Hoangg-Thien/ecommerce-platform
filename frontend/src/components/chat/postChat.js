// Keep chat independent of the authenticated Axios interceptors.
export function postChat(message, sessionId, signal, base = import.meta.env?.VITE_API_BASE_URL) {
  const api = (base || 'http://localhost:8080/api/v1').replace(/\/+$/, '');
  return fetch(`${api}/ai/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, ...(sessionId && { session_id: sessionId }) }),
    credentials: 'omit',
    redirect: 'error',
    signal,
  });
}
