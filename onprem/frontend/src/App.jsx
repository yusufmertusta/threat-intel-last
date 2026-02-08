import React, { Suspense } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { ConfigProvider, theme, Spin } from 'antd';
import Login from './pages/Login';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider, useTheme } from './context/ThemeContext';
import './styles/App.css';

// Lazy load layouts based on environment
const OnPremLayout = React.lazy(() => import('./layouts/OnPremLayout'));

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { token } = useAuth();
  const location = useLocation();

  if (!token) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
};

// Theme-aware App content
const AppContent = () => {
  const { effectiveTheme } = useTheme();

  // Dynamic theme tokens based on effectiveTheme
  const lightTokens = {
    colorPrimary: '#dc2626',
    colorBgBase: '#f8f5f5',
    colorBgContainer: '#ffffff',
    colorBgElevated: '#ffffff',
    colorBorder: 'rgba(220, 38, 38, 0.2)',
    colorText: '#1a0a0a',
    colorTextSecondary: '#5c3a3a',
    borderRadius: 8,
    fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
  };

  const darkTokens = {
    colorPrimary: '#dc2626',
    colorBgBase: '#0a0505',
    colorBgContainer: '#120909',
    colorBgElevated: '#150a0a',
    colorBorder: 'rgba(220, 38, 38, 0.3)',
    colorText: '#ffffff',
    colorTextSecondary: '#fecaca',
    borderRadius: 8,
    fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
  };

  return (
    <ConfigProvider
      theme={{
        algorithm: effectiveTheme === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm,
        token: effectiveTheme === 'dark' ? darkTokens : lightTokens,
      }}
    >
      <AuthProvider>
        <Router>
          <Suspense fallback={
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
              <Spin size="large" />
            </div>
          }>
            <Routes>
              <Route path="/login" element={<Login />} />

              {/* On-Prem Build Routes */}
              <Route path="/onprem/*" element={
                <ProtectedRoute>
                  <OnPremLayout />
                </ProtectedRoute>
              } />

              {/* Default Redirects */}
              <Route path="*" element={
                <Navigate to="/onprem" replace />
              } />
            </Routes>
          </Suspense>
        </Router>
      </AuthProvider>
    </ConfigProvider>
  );
};

function App() {
  return (
    <ThemeProvider>
      <AppContent />
    </ThemeProvider>
  );
}

export default App;

