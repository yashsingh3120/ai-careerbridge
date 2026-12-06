import { useState, type ReactNode } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Center } from '@astryxdesign/core/Center';
import { Spinner } from '@astryxdesign/core/Spinner';
import { Theme } from '@astryxdesign/core/theme';
import { defaultThemeSlug, themes } from '../astryx-themes';
import { AppLayout } from '@/components/AppLayout';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import { AIStudioPage } from '@/pages/AIStudioPage';
import { AdminPortalPage } from '@/pages/AdminPortalPage';
import { ApplicationsPage } from '@/pages/ApplicationsPage';
import { CompaniesPage } from '@/pages/CompaniesPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { DrivesPage } from '@/pages/DrivesPage';
import { JobsPage } from '@/pages/JobsPage';
import { LoginPage } from '@/pages/LoginPage';
import { ReportsNotificationsPage } from '@/pages/ReportsNotificationsPage';
import { ResumeSkillsPage } from '@/pages/ResumeSkillsPage';
import type { UserRole } from '@/types';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 20_000,
      retry: 1,
    },
  },
});

function RoleRoute({
  allowedRoles,
  children,
}: {
  allowedRoles: UserRole[];
  children: ReactNode;
}) {
  const { user } = useAuth();
  if (!user || !allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
}

function ProtectedRoutes({
  colorMode,
  onToggleColorMode,
}: {
  colorMode: 'light' | 'dark';
  onToggleColorMode: () => void;
}) {
  const { user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Center minHeight="100dvh" padding={10}>
        <Spinner size="lg" label="Loading AI CareerBridge workspace..." />
      </Center>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return (
    <AppLayout colorMode={colorMode} onToggleColorMode={onToggleColorMode}>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/jobs" element={<JobsPage />} />
        <Route path="/drives" element={<DrivesPage />} />
        <Route path="/companies" element={<CompaniesPage />} />
        <Route path="/applications" element={<ApplicationsPage />} />
        <Route
          path="/resume-skills"
          element={
            <RoleRoute allowedRoles={['STUDENT']}>
              <ResumeSkillsPage />
            </RoleRoute>
          }
        />
        <Route
          path="/ai-studio"
          element={
            <RoleRoute allowedRoles={['STUDENT']}>
              <AIStudioPage />
            </RoleRoute>
          }
        />
        <Route path="/reports" element={<ReportsNotificationsPage />} />
        <Route
          path="/admin-portal"
          element={
            <RoleRoute allowedRoles={['SUPER_ADMIN', 'PLACEMENT_OFFICER']}>
              <AdminPortalPage />
            </RoleRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppLayout>
  );
}

function PublicOnlyRoute({ children }: { children: ReactNode }) {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return (
      <Center minHeight="100dvh" padding={10}>
        <Spinner size="lg" label="Checking session..." />
      </Center>
    );
  }
  if (user) {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
}

export function App() {
  const [colorMode, setColorMode] = useState<'light' | 'dark'>('light');

  return (
    <Theme theme={themes[defaultThemeSlug]} mode={colorMode}>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route
                path="/login"
                element={
                  <PublicOnlyRoute>
                    <LoginPage />
                  </PublicOnlyRoute>
                }
              />
              <Route
                path="/*"
                element={
                  <ProtectedRoutes
                    colorMode={colorMode}
                    onToggleColorMode={() =>
                      setColorMode(prev => (prev === 'light' ? 'dark' : 'light'))
                    }
                  />
                }
              />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </QueryClientProvider>
    </Theme>
  );
}

export default App;
