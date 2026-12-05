import { useEffect, useState } from 'react';

export async function request(path, { body, ...options } = {}) {
  let response;
  try {
    response = await fetch('/api/v1' + path, {
      ...options,
      ...(body === undefined ? {} : {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      }),
    });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('Could not reach the backend. Check that it is running and try again.');
  }

  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    const detail = data?.detail;
    const validationMessage = Array.isArray(detail) ? detail.map(item => item.msg).join(' ') : '';
    throw new Error(typeof detail === 'string' ? detail : validationMessage || 'The backend could not complete the request. Try again.');
  }
  return data;
}

export function useResource(path) {
  const [result, setResult] = useState({});
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    request(path, { signal: controller.signal }).then(
      data => {
        if (!controller.signal.aborted) setResult({ path, attempt, data });
      },
      error => {
        if (!controller.signal.aborted) setResult({ path, attempt, error: error.message });
      },
    );
    return () => controller.abort();
  }, [path, attempt]);

  const current = result.path === path && result.attempt === attempt ? result : {};
  return {
    data: current.data,
    error: current.error,
    loading: Boolean(path && !current.data && !current.error),
    retry: () => setAttempt(value => value + 1),
  };
}
