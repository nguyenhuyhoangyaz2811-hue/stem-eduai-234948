import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { ToastProvider } from './components/UI/Toast';
import ErrorBoundary from './components/UI/ErrorBoundary';
import PageSkeleton from './components/UI/PageSkeleton';
import ProtectedRoute from './components/Auth/ProtectedRoute';

import LoginPage from './pages/LoginPage';
import StudentHubPage from './pages/StudentHubPage';
import CurriculumPage from './pages/CurriculumPage';
import LessonDetailPage from './pages/LessonDetailPage';
import QuizAIPage from './pages/QuizAIPage';
import MistakeNotebookPage from './pages/MistakeNotebookPage';

// Tách chunk tự động (Code Splitting) cho các trang đồ thị, Canvas, Lớp học, Xưởng Giải tích & Học bạ
const SpacedReviewPage = lazy(() => import('./pages/SpacedReviewPage'));
const LearningPathPage = lazy(() => import('./pages/LearningPathPage'));
const ChallengeArenaPage = lazy(() => import('./pages/ChallengeArenaPage'));
const SimulationCatalogPage = lazy(() => import('./pages/SimulationCatalogPage'));
const SimulationLabPage = lazy(() => import('./pages/SimulationLabPage'));
const ClassroomsPage = lazy(() => import('./pages/ClassroomsPage'));
const ClassroomDetailPage = lazy(() => import('./pages/ClassroomDetailPage'));
const InteractiveMathCodeLabPage = lazy(() => import('./pages/InteractiveMathCodeLabPage'));
const CodingAcademyPage = lazy(() => import('./pages/CodingAcademyPage'));
const CodingLessonPage = lazy(() => import('./pages/CodingLessonPage'));
const EnglishStudioPage = lazy(() => import('./pages/EnglishStudioPage'));
const EnglishLessonPage = lazy(() => import('./pages/EnglishLessonPage'));
const AIMLAnalyticsPage = lazy(() => import('./pages/AIMLAnalyticsPage'));
const DocumentStudioPage = lazy(() => import('./pages/DocumentStudioPage'));
const StudyFocusPage = lazy(() => import('./pages/StudyFocusPage'));
const PortfolioPage = lazy(() => import('./pages/PortfolioPage'));
const MasterDetailPage = lazy(() => import('./pages/MasterDetailPage'));
const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const AdminPage = lazy(() => import('./pages/AdminPage'));

function LazyFallback() {
  return (
    <div className="min-h-screen bg-canvas p-6 md:p-10">
      <div className="max-w-[1600px] mx-auto">
        <PageSkeleton variant="dashboard" />
      </div>
    </div>
  );
}

function DefaultRoleRedirect() {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (user.role === 'ADMIN') return <Navigate to="/admin/system" replace />;
  if (user.role === 'TEACHER') return <Navigate to="/teacher/dashboard" replace />;
  return <Navigate to="/student/home" replace />;
}

export default function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider>
        <AuthProvider>
          <ToastProvider>
            <BrowserRouter>
              <Suspense fallback={<LazyFallback />}>
                <Routes>
                  <Route path="/login" element={<LoginPage />} />
                  <Route
                    path="/student/home"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <StudentHubPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/student/review"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <SpacedReviewPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/student/focus"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <StudyFocusPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/student/path"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <LearningPathPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/student/arena"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <ChallengeArenaPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/student/portfolio"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <PortfolioPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/classrooms"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <ClassroomsPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/classrooms/:classId"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <ClassroomDetailPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/sandbox"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <InteractiveMathCodeLabPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/coding"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <CodingAcademyPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/coding/lessons/:slug"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <CodingLessonPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/english"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <EnglishStudioPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/english/lessons/:slug"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <EnglishLessonPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/documents"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <DocumentStudioPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/ai-lab"
                    element={
                      <ProtectedRoute allowedRoles={['TEACHER', 'ADMIN']}>
                        <AIMLAnalyticsPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/curriculum"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <CurriculumPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/lessons/:id"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <LessonDetailPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/simulations"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <SimulationCatalogPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/simulations/:simId"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <SimulationLabPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/lessons/:id/simulation"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                        <SimulationLabPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/quizzes"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER']}>
                        <QuizAIPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/quizzes/:id/result-ai"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER']}>
                        <QuizAIPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/student/mistakes"
                    element={
                      <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER']}>
                        <MistakeNotebookPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/teacher/quizzes-master-detail"
                    element={
                      <ProtectedRoute allowedRoles={['TEACHER', 'ADMIN']}>
                        <MasterDetailPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/teacher/dashboard"
                    element={
                      <ProtectedRoute allowedRoles={['TEACHER', 'ADMIN']}>
                        <DashboardPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/admin/system"
                    element={
                      <ProtectedRoute allowedRoles={['ADMIN']}>
                        <AdminPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route path="*" element={<DefaultRoleRedirect />} />
                </Routes>
              </Suspense>
            </BrowserRouter>
          </ToastProvider>
        </AuthProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}
