import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { api } from '@/api/client';
import type { RecruiterProfile, StudentProfile, User } from '@/types';

interface AuthState {
  user: User | null;
  studentProfile: StudentProfile | null;
  recruiterProfile: RecruiterProfile | null;
  isLoading: boolean;
}

export interface RegisterResult {
  approvalPending?: boolean;
  detail?: string;
}

interface AuthContextValue extends AuthState {
  login: (identifier: string, password: string) => Promise<void>;
  register: (payload: Record<string, unknown>) => Promise<RegisterResult>;
  googleLogin: (credential: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    studentProfile: null,
    recruiterProfile: null,
    isLoading: true,
  });

  const refreshMe = useCallback(async () => {
    const token = localStorage.getItem('cb_access_token');
    if (!token) {
      setState({ user: null, studentProfile: null, recruiterProfile: null, isLoading: false });
      return;
    }
    try {
      const { data } = await api.get('/auth/me/');
      setState({
        user: data.user,
        studentProfile: data.student_profile ?? null,
        recruiterProfile: data.recruiter_profile ?? null,
        isLoading: false,
      });
    } catch {
      localStorage.removeItem('cb_access_token');
      localStorage.removeItem('cb_refresh_token');
      setState({ user: null, studentProfile: null, recruiterProfile: null, isLoading: false });
    }
  }, []);

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  useEffect(() => {
    const handleExpired = () => {
      setState({ user: null, studentProfile: null, recruiterProfile: null, isLoading: false });
    };
    window.addEventListener('cb:auth-expired', handleExpired);
    return () => window.removeEventListener('cb:auth-expired', handleExpired);
  }, []);

  const applyAuthResponse = (data: {
    access: string;
    refresh: string;
    user: User;
    student_profile?: StudentProfile;
    recruiter_profile?: RecruiterProfile;
  }) => {
    localStorage.setItem('cb_access_token', data.access);
    localStorage.setItem('cb_refresh_token', data.refresh);
    setState({
      user: data.user,
      studentProfile: data.student_profile ?? null,
      recruiterProfile: data.recruiter_profile ?? null,
      isLoading: false,
    });
  };

  const login = async (identifier: string, password: string) => {
    const { data } = await api.post('/auth/login/', { identifier, password });
    applyAuthResponse(data);
  };

  const register = async (payload: Record<string, unknown>): Promise<RegisterResult> => {
    const { data } = await api.post('/auth/register/', payload);
    if (data.approval_pending) {
      return { approvalPending: true, detail: data.detail };
    }
    applyAuthResponse(data);
    return { approvalPending: false };
  };

  const googleLogin = async (credential: string) => {
    const { data } = await api.post('/auth/google/', { credential });
    applyAuthResponse(data);
  };

  const logout = async () => {
    const refresh = localStorage.getItem('cb_refresh_token');
    try {
      await api.post('/auth/logout/', { refresh });
    } catch {
      // Ignore network errors during logout cleanup
    }
    localStorage.removeItem('cb_access_token');
    localStorage.removeItem('cb_refresh_token');
    setState({ user: null, studentProfile: null, recruiterProfile: null, isLoading: false });
  };

  return (
    <AuthContext.Provider value={{ ...state, login, register, googleLogin, logout, refreshMe }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
