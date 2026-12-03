import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  timeout: 10000,
});

// Tự động đính kèm JWT Token cho các yêu cầu đã đăng nhập
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('stem_jwt_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default api;
