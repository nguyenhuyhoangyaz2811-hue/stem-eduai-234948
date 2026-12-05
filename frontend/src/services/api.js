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

/** Phân hệ Học Tiếng Anh Toàn diện (English Studio V6.1) */
export async function getEnglishOverview() {
  const { data } = await api.get('/english/overview');
  return data;
}

export async function updateEnglishPreferences(payload) {
  const { data } = await api.put('/english/preferences', payload);
  return data;
}

export async function getEnglishLessons(params = {}) {
  const { data } = await api.get('/english/lessons', { params });
  return data;
}

export async function getEnglishLessonDetail(slug) {
  const { data } = await api.get(`/english/lessons/${slug}`);
  return data;
}

export async function checkEnglishExercise(exerciseId, answer) {
  const { data } = await api.post(`/english/exercises/${exerciseId}/check`, { answer });
  return data;
}

export async function completeEnglishLesson(slug) {
  const { data } = await api.post(`/english/lessons/${slug}/complete`);
  return data;
}

export async function getEnglishPlacement() {
  const { data } = await api.get('/english/placement');
  return data;
}

export async function submitEnglishPlacement(answers, applyPreferences = false) {
  const { data } = await api.post('/english/placement/submit', {
    answers,
    apply_preferences: applyPreferences,
  });
  return data;
}

/** Phòng Luyện nói Tiếng Anh chấm phát âm từng từ (V7.0) */
export async function evaluateEnglishSpeaking(payload) {
  const { data } = await api.post('/english/speaking/evaluate', payload);
  return data;
}

export async function getEnglishSpeakingHistory(limit = 10) {
  const { data } = await api.get('/english/speaking/history', { params: { limit } });
  return data;
}

/** Phòng Luyện Viết Tiếng Anh AI chấm 4 tiêu chí IELTS / VSTEP / THPT (V8.0-B) */
export async function getEnglishWritingPrompts() {
  const { data } = await api.get('/english/writing/prompts');
  return data;
}

export async function evaluateEnglishWriting(payload) {
  const { data } = await api.post('/english/writing/evaluate', payload, { timeout: 20000 });
  return data;
}

export async function getEnglishWritingHistory(limit = 10) {
  const { data } = await api.get('/english/writing/history', { params: { limit } });
  return data;
}

/** Lõi Machine Learning tự huấn luyện .joblib (V7.0) */
export async function getMLMetrics() {
  const { data } = await api.get('/ml/metrics');
  return data;
}

export async function getMyMLPrediction() {
  const { data } = await api.get('/ml/predict/me');
  return data;
}

export async function getAllStudentsMLPrediction() {
  const { data } = await api.get('/ml/predict/students');
  return data;
}

export async function simulateMLScenario(features) {
  const { data } = await api.post('/ml/simulate', features);
  return data;
}

export async function retrainMLModels(payload = { seed: 42, include_db_records: true }) {
  const { data } = await api.post('/ml/retrain', payload, { timeout: 30000 });
  return data;
}

/** Gợi ý Lộ trình Cá nhân hóa Đa lĩnh vực & Local Vector RAG (V8.0-A) */
export async function getMyMLRecommendations() {
  const { data } = await api.get('/ml/recommendations/me');
  return data;
}

export async function askLocalRag(query, topK = 3) {
  const { data } = await api.post('/ml/rag/ask', { query, top_k: topK });
  return data;
}

export async function getLocalRagStatus() {
  const { data } = await api.get('/ml/rag/status');
  return data;
}

/** Trợ lý Học qua Tài liệu PDF / DOCX / TXT / MD (V7.0) */
export async function listStudyDocuments() {
  const { data } = await api.get('/documents');
  return data;
}

export async function uploadStudyDocument(file, subjectTag = '') {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('subject_tag', subjectTag);
  const { data } = await api.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 30000,
  });
  return data;
}

export async function analyzePastedDocument(payload) {
  const { data } = await api.post('/documents/analyze-text', payload, { timeout: 20000 });
  return data;
}

export async function getStudyDocumentDetail(docId) {
  const { data } = await api.get(`/documents/${docId}`);
  return data;
}

export async function deleteStudyDocument(docId) {
  const { data } = await api.delete(`/documents/${docId}`);
  return data;
}

export async function importDocumentToSM2(docId) {
  const { data } = await api.post(`/documents/${docId}/import-sm2`);
  return data;
}

/** Phòng Tập trung Tự học Pomodoro & Thống kê chuyên cần (V8.0-C) */
export async function createFocusSession(payload) {
  const { data } = await api.post('/focus/sessions', payload);
  return data;
}

export async function getFocusStats() {
  const { data } = await api.get('/focus/stats');
  return data;
}

/** Gia sư AI Toàn năng Pando AI Tutor (NLP Intent .joblib + System KB + RAG + Planner V8.1) */
export async function chatWithPandoTutor(payload) {
  const { data } = await api.post('/tutor/chat', payload, { timeout: 15000 });
  return data;
}

export async function getTutorHistory(limit = 30) {
  const { data } = await api.get('/tutor/history', { params: { limit } });
  return data;
}

export async function clearTutorHistory() {
  const { data } = await api.delete('/tutor/history');
  return data;
}

export async function getTutorReminders() {
  const { data } = await api.get('/tutor/reminders');
  return data;
}

export async function getTutorActivePlan() {
  const { data } = await api.get('/tutor/plans');
  return data;
}

export async function generateTutorPlan(payload) {
  const { data } = await api.post('/tutor/plans/generate', payload);
  return data;
}

export async function toggleTutorPlanItem(itemId, isCompleted) {
  const { data } = await api.patch(`/tutor/plans/items/${itemId}`, {
    is_completed: Boolean(isCompleted),
  });
  return data;
}

export async function getTutorIntentMetrics() {
  const { data } = await api.get('/tutor/intent-metrics');
  return data;
}

export async function retrainTutorIntentModel(seed = 42) {
  const { data } = await api.post('/tutor/retrain-intent', { seed }, { timeout: 30000 });
  return data;
}

/** Năng lực Agentic & Active Learning của Pando AI Tutor Pro (V8.2) */
export async function answerTutorMiniQuiz(questionId, selectedOption) {
  const { data } = await api.post('/tutor/quiz/answer', {
    question_id: questionId,
    selected_option: selectedOption,
  });
  return data;
}

export async function createTutorQuickFlashcard(payload) {
  const { data } = await api.post('/tutor/tools/quick-flashcard', payload);
  return data;
}

export async function submitTutorFeedback(payload) {
  const { data } = await api.post('/tutor/feedback', payload);
  return data;
}

export async function getTutorActiveLearning(limit = 30) {
  const { data } = await api.get('/tutor/active-learning', { params: { limit } });
  return data;
}

export async function reviewTutorActiveSample(sampleId, payload) {
  const { data } = await api.patch(`/tutor/active-learning/${sampleId}`, payload);
  return data;
}

/** Pando Teacher Copilot: Kho Bản nháp Sư phạm, Giao bài 1 chạm & Tổng quan Lớp (V8.3) */
export async function getTutorTeacherOverview() {
  const { data } = await api.get('/tutor/teacher/overview-context');
  return data;
}

export async function getTutorTeacherDrafts(limit = 40) {
  const { data } = await api.get('/tutor/teacher/drafts', { params: { limit } });
  return data;
}

export async function createTutorTeacherDraft(payload) {
  const { data } = await api.post('/tutor/teacher/drafts', payload);
  return data;
}

export async function deleteTutorTeacherDraft(draftId) {
  const { data } = await api.delete(`/tutor/teacher/drafts/${draftId}`);
  return data;
}

export async function createTutorTeacherQuickAssignment(payload) {
  const { data } = await api.post('/tutor/teacher/quick-assignment', payload);
  return data;
}

export default api;
