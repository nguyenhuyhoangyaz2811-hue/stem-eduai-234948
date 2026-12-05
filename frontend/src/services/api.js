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

// Tự động dọn phiên hết hạn / không hợp lệ khi API trả về 401 Unauthorized (G4.2)
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const reqUrl = error.config?.url || '';
    if (status === 401 && !reqUrl.includes('/auth/login')) {
      localStorage.removeItem('stem_jwt_token');
      localStorage.removeItem('stem_user');
      if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

/** Học sinh tự cập nhật Khối lớp (6–12), Bộ SGK, họ tên — user_id luôn lấy từ JWT phía máy chủ */
export async function updateMyProfile(payload) {
  const { data } = await api.patch('/auth/me/profile', payload);
  return data;
}

export default api;
