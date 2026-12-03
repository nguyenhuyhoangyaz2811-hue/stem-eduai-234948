import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/Auth/ProtectedRoute';
import LoginPage from './pages/LoginPage';
import CurriculumPage from './pages/CurriculumPage';
import SimulationLabPage from './pages/SimulationLabPage';
import QuizAIPage from './pages/QuizAIPage';
import MasterDetailPage from './pages/MasterDetailPage';
import DashboardPage from './pages/DashboardPage';
import AdminPage from './pages/AdminPage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/curriculum"
            element={
              <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER', 'ADMIN']}>
                <CurriculumPage />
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
            path="/quizzes/:id/result-ai"
            element={
              <ProtectedRoute allowedRoles={['STUDENT', 'TEACHER']}>
                <QuizAIPage />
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
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
