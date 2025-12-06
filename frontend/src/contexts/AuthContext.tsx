/* eslint-disable react-refresh/only-export-components */
import React, { createContext, useContext, useState, useEffect } from 'react';
import { authService } from '@/services/authService';
import type { LoginRequest, LoginResponse } from '@/services/authService';

import { chatService } from "@/services/chatService";

interface AuthContextType {
  user: LoginResponse['user'] | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (credentials: LoginRequest) => Promise<void>;
  logout: () => void;
  error: string | null;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<LoginResponse['user'] | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const initializeAuth = async () => {
      try {
        const token = localStorage.getItem('token');
        if (token) {
          // Validate token with backend
          const userData = await authService.validateToken(token);
          if (userData && userData.user) {
            setUser(userData.user);
          }
          else {
            localStorage.removeItem('token');
            console.log('Token invalid, removed from storage');
          }
        }
      } catch {
        // Token is invalid, remove it
        localStorage.removeItem('token');
        console.log('Invalid token, removed from storage');
      } finally {
        setIsLoading(false);
      }
    };

    initializeAuth();
  }, []);

  useEffect(() => {
    if (user) {
      console.log("Connecting chatService for user:", user.id);
      chatService.connect(user.id);
    } else {
      console.log("Disconnecting chatService");
      chatService.disconnect();
    }
  }, [user]);

  const login = async (credentials: LoginRequest) => {
    try {
      setError(null);
      setIsLoading(true);

      const response = await authService.login(credentials);
      localStorage.setItem('token', response.access_token);
      console.log("Login response: ", response);

      // Store token
      // localStorage.setItem('token', response.token);
      setUser(response.user);

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const logout = async () => {
    localStorage.removeItem('token');
    setUser(null);
    setError(null);
    chatService.disconnect();
  };

  const value: AuthContextType = {
    user,
    isAuthenticated: !!user,
    isLoading,
    login,
    logout,
    error
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
