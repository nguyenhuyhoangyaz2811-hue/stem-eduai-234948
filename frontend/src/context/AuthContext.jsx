import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import api, { updateMyProfile } from '../services/api';
import { setStoredTextbook } from '../constants/stemConstants';

const AuthContext = createContext(null);

function readSavedUser() {
  try {
    const saved = localStorage.getItem('stem_user');
    return saved ? JSON.parse(saved) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(readSavedUser);
  const [gradeModalOpen, setGradeModalOpen] = useState(false);

  // Ghi hồ sơ mới vào state + localStorage và đồng bộ bộ SGK mặc định cho các trang đang mount
  const persistUser = useCallback((nextUser) => {
    localStorage.setItem('stem_user', JSON.stringify(nextUser));
    if (nextUser?.preferred_textbook) setStoredTextbook(nextUser.preferred_textbook);
    setUser(nextUser);
  }, []);

  const saveSession = useCallback(
    (data) => {
      localStorage.setItem('stem_jwt_token', data.access_token);
      persistUser(data.user);
    },
    [persistUser]
  );

  // Tải lại hồ sơ từ SQLite khi mở/F5 trang để khối lớp luôn khớp dữ liệu máy chủ
  useEffect(() => {
    if (!localStorage.getItem('stem_jwt_token')) return;
    api
      .get('/auth/me')
      .then((res) => persistUser({ ...readSavedUser(), ...res.data }))
      .catch(() => {});
  }, [persistUser]);

  const login = useCallback(
    async (identifier, password) => {
      const { data } = await api.post('/auth/login', { identifier, password });
      saveSession(data);
      return data.user;
    },
    [saveSession]
  );

  const register = useCallback(
    async (form) => {
      const { data } = await api.post('/auth/register', form);
      saveSession(data);
      return data.user;
    },
    [saveSession]
  );

  const logout = useCallback(() => {
    localStorage.removeItem('stem_jwt_token');
    localStorage.removeItem('stem_user');
    setGradeModalOpen(false);
    setUser(null);
  }, []);

  // Chỉ cập nhật state khi máy chủ xác nhận thành công (lỗi mạng giữ nguyên lớp cũ)
  const updateUserProfile = useCallback(
    async (patchPayload) => {
      const data = await updateMyProfile(patchPayload);
      persistUser({ ...readSavedUser(), ...data });
      return data;
    },
    [persistUser]
  );

  const openGradeModal = useCallback(() => setGradeModalOpen(true), []);
  const closeGradeModal = useCallback(() => setGradeModalOpen(false), []);

  const value = useMemo(
    () => ({
      user,
      login,
      register,
      logout,
      updateUserProfile,
      updateProfile: updateUserProfile,
      gradeModalOpen,
      openGradeModal,
      closeGradeModal,
    }),
    [user, login, register, logout, updateUserProfile, gradeModalOpen, openGradeModal, closeGradeModal]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
