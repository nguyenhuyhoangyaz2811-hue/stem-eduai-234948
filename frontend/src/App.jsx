import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import LoginPage from './pages/LoginPage';
import SimulationLabPage from './pages/SimulationLabPage';
import QuizAIPage from './pages/QuizAIPage';
import MasterDetailPage from './pages/MasterDetailPage';
import DashboardPage from './pages/DashboardPage';
import AdminPage from './pages/AdminPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/lessons/:id/simulation" element={<SimulationLabPage />} />
        <Route path="/quizzes/:id/result-ai" element={<QuizAIPage />} />
        <Route path="/teacher/quizzes-master-detail" element={<MasterDetailPage />} />
        <Route path="/teacher/dashboard" element={<DashboardPage />} />
        <Route path="/admin/system" element={<AdminPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
