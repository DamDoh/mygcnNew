import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authAPI } from '../lib/api';
import { setCurrentUser, clearAuthData, getCurrentUser, isAuthenticated } from '../lib/utils';

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(getCurrentUser());
  const [loading, setLoading] = useState(true);
  const [isLoggedIn, setIsLoggedIn] = useState(isAuthenticated());

  useEffect(() => {
    const checkAuth = async () => {
      try {
        // Always try getMe() — httpOnly cookie persists across refreshes
        const response = await authAPI.getMe();
        setUser(response.data);
        setCurrentUser(response.data);
        setIsLoggedIn(true);
      } catch (error) {
        // 401 is expected when not logged in — silently clear state
        clearAuthData();
        setUser(null);
        setIsLoggedIn(false);
      }
      setLoading(false);
    };
    
    checkAuth();
  }, []);

  const login = async (email, password) => {
    const response = await authAPI.login({ email, password });
    // Backend sets httpOnly cookie and returns {user, access_token, csrf_token, ...}
    const userData = response.data.user || response.data;
    setCurrentUser(userData);
    setUser(userData);
    setIsLoggedIn(true);
    return userData;
  };

  const register = async (data) => {
    const response = await authAPI.register(data);
    // Backend sets httpOnly cookie and returns {user, access_token, ...}
    const userData = response.data.user || response.data;
    setCurrentUser(userData);
    setUser(userData);
    setIsLoggedIn(true);
    return userData;
  };

  const logout = async () => {
    try {
      await authAPI.logout();
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      clearAuthData();
      setUser(null);
      setIsLoggedIn(false);
    }
  };

  const updateUser = (updatedData) => {
    const newUser = { ...user, ...updatedData };
    setUser(newUser);
    setCurrentUser(newUser);
  };

  const loginWithUserData = useCallback((userData) => {
    setCurrentUser(userData);
    setUser(userData);
    setIsLoggedIn(true);
  }, []);

  const value = {
    user,
    loading,
    isLoggedIn,
    login,
    register,
    logout,
    updateUser,
    loginWithUserData
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};
