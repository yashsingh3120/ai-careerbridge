import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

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
    if (error.response?.status === 401 && !originalRequest._retry) {
      const refresh = localStorage.getItem('cb_refresh_token');
      if (refresh) {
        originalRequest._retry = true;
        try {
          const res = await axios.post(`${API_BASE_URL}/auth/refresh/`, { refresh });
          const nextAccess = res.data.access;
          localStorage.setItem('cb_access_token', nextAccess);
          originalRequest.headers.Authorization = `Bearer ${nextAccess}`;
          return api(originalRequest);
        } catch {
          localStorage.removeItem('cb_access_token');
          localStorage.removeItem('cb_refresh_token');
        }
      }
    }
    return Promise.reject(error);
  },
);

export function unwrapResults<T>(payload: T[] | { results: T[] }): T[] {
  return Array.isArray(payload) ? payload : payload?.results ?? [];
}

export async function downloadAuthenticatedBlob(path: string, filename: string): Promise<void> {
  const response = await api.get(path, { responseType: 'blob' });
  const blobUrl = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement('a');
  link.href = blobUrl;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
}
