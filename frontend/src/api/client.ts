import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

const AUTH_NO_RETRY_PATHS = ['/auth/login/', '/auth/register/', '/auth/refresh/', '/auth/google/'];

api.interceptors.request.use(config => {
  const token = localStorage.getItem('cb_access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  response => response,
  async error => {
    const originalRequest = error.config;
    const url: string = originalRequest?.url || '';
    const isAuthEndpoint = AUTH_NO_RETRY_PATHS.some(path => url.includes(path));

    if (error.response?.status === 401 && !originalRequest?._retry && !isAuthEndpoint) {
      const refresh = localStorage.getItem('cb_refresh_token');
      if (refresh) {
        originalRequest._retry = true;
        try {
          const res = await axios.post(`${API_BASE_URL}/auth/refresh/`, { refresh });
          const nextAccess = res.data.access;
          const nextRefresh = res.data.refresh;
          localStorage.setItem('cb_access_token', nextAccess);
          if (nextRefresh) {
            localStorage.setItem('cb_refresh_token', nextRefresh);
          }
          originalRequest.headers.Authorization = `Bearer ${nextAccess}`;
          return api(originalRequest);
        } catch {
          localStorage.removeItem('cb_access_token');
          localStorage.removeItem('cb_refresh_token');
          window.dispatchEvent(new Event('cb:auth-expired'));
        }
      }
    }
    return Promise.reject(error);
  },
);

export function unwrapResults<T>(payload: T[] | { results: T[] }): T[] {
  return Array.isArray(payload) ? payload : payload?.results ?? [];
}

export function extractApiError(err: unknown, fallback: string): string {
  const data = (err as { response?: { data?: unknown } })?.response?.data;
  if (!data) return fallback;
  if (typeof data === 'string') return data;
  if (typeof data === 'object') {
    const obj = data as Record<string, unknown>;
    if (typeof obj.detail === 'string') return obj.detail;
    if (Array.isArray(obj.non_field_errors) && typeof obj.non_field_errors[0] === 'string') {
      return obj.non_field_errors[0];
    }
    for (const val of Object.values(obj)) {
      if (Array.isArray(val) && typeof val[0] === 'string') return val[0];
      if (typeof val === 'string') return val;
    }
  }
  return fallback;
}

export async function downloadAuthenticatedBlob(path: string, filename: string): Promise<void> {
  try {
    const response = await api.get(path, { responseType: 'blob' });
    const blobUrl = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = blobUrl;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(blobUrl);
  } catch (err: unknown) {
    const response = (err as { response?: { data?: unknown } })?.response;
    if (response?.data instanceof Blob) {
      try {
        const text = await response.data.text();
        if (text) {
          try {
            response.data = JSON.parse(text);
          } catch {
            if (!text.trim().startsWith('<')) {
              response.data = text;
            }
          }
        }
      } catch {
        // Keep original blob error if reading fails
      }
    }
    throw err;
  }
}
