/**
 * API Service for VoiceRAG Backend
 * Handles all API calls to the backend
 */
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle token refresh on 401
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Token expired, clear and redirect to login
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ============================================================================
// Authentication APIs
// ============================================================================

export const signup = async (data) => {
  const response = await api.post('/auth/signup', data);
  return response.data;
};

export const login = async (email, password) => {
  const response = await api.post('/auth/login', { email, password });

  // Store tokens
  if (response.data.access_token) {
    localStorage.setItem('access_token', response.data.access_token);
    localStorage.setItem('refresh_token', response.data.refresh_token);
    localStorage.setItem('user', JSON.stringify(response.data.user));
  }

  return response.data;
};

export const logout = () => {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('user');
};

export const getCurrentUser = async () => {
  const response = await api.get('/auth/me');
  return response.data;
};

// ============================================================================
// File APIs
// ============================================================================

export const uploadFile = async (file, onProgress) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post('/api/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      const percentCompleted = Math.round(
        (progressEvent.loaded * 100) / progressEvent.total
      );
      if (onProgress) onProgress(percentCompleted);
    },
  });

  return response.data;
};

export const listFiles = async () => {
  const response = await api.get('/api/files');
  return response.data;
};

export const deleteFile = async (fileId) => {
  const response = await api.delete(`/api/files/${fileId}`);
  return response.data;
};

// ============================================================================
// Chat APIs
// ============================================================================

export const sendChatMessage = async (query, mode = 'file', sessionId = null) => {
  const response = await api.post('/api/chat', {
    query,
    mode,
    session_id: sessionId,
  });
  return response.data;
};

// ============================================================================
// Admin APIs (Organization only)
// ============================================================================

export const createConnection = async (connectionData) => {
  const response = await api.post('/api/admin/connections', connectionData);
  return response.data;
};

export const getConnections = async () => {
  const response = await api.get('/api/admin/connections');
  return response.data;
};

export const getSchema = async (connectionId) => {
  const response = await api.get(`/api/admin/schema/${connectionId}`);
  return response.data;
};

export default api;
