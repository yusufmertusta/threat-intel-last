import React, { Suspense } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { ConfigProvider, theme, Spin } from 'antd';
import Login from './pages/Login';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider, useTheme } from './context/ThemeContext';
import './styles/App.css';
import dayjs from 'dayjs';
import utc from 'dayjs/plugin/utc';
import timezone from 'dayjs/plugin/timezone';

dayjs.extend(utc);
dayjs.extend(timezone);
dayjs.tz.setDefault("Europe/Istanbul");

// Lazy load layouts based on environment
const CloudLayout = React.lazy(() => import('./layouts/CloudLayout'));

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { token } = useAuth();
  const location = useLocation();

  if (!token) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
};

// Theme tokens
const darkTokens = {
  colorPrimary: '#a371f7',
  colorBgBase: '#0d1117',
  colorBgContainer: '#161b22',
  colorBgElevated: '#1c2128',
  colorBorder: '#30363d',
  colorText: '#e6edf3',
  colorTextSecondary: '#8b949e',
  borderRadius: 8,
  fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
};

const lightTokens = {
  colorPrimary: '#dc2626',
  colorBgBase: '#fafafa',
  colorBgContainer: '#ffffff',
  colorBgElevated: '#ffffff',
  colorBorder: 'rgba(220, 38, 38, 0.2)',
  colorText: '#1a0a0a',
  colorTextSecondary: '#4a3535',
  borderRadius: 8,
  fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
};

// App content with dynamic theme
const AppContent = () => {
  const { effectiveTheme } = useTheme();
  const isDark = effectiveTheme === 'dark';

  return (
    <ConfigProvider
      theme={{
        algorithm: isDark ? theme.darkAlgorithm : theme.defaultAlgorithm,
        token: isDark ? darkTokens : lightTokens,
      }}
    >
      <AuthProvider>
        <Router>
          <Suspense fallback={
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', background: isDark ? '#0d1117' : '#fafafa' }}>
              <Spin size="large" />
            </div>
          }>
            <Routes>
              <Route path="/login" element={<Login />} />

              {/* Cloud Build Routes */}
              <Route path="/cloud/*" element={
                <ProtectedRoute>
                  <CloudLayout />
                </ProtectedRoute>
              } />

              {/* Default Redirects */}
              <Route path="*" element={
                <Navigate to="/cloud" replace />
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
