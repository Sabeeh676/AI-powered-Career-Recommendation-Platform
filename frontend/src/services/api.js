import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' },
});

// Attach JWT to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Handle 401 globally
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

// Auth
export const authService = {
  signup: (data) => api.post('/api/auth/signup', data),
  login: (data) => api.post('/api/auth/login', data),
  me: () => api.get('/api/auth/me'),
};

// Chat
export const chatService = {
  sendMessage: (data) => api.post('/api/chat/', data),
  getSessions: () => api.get('/api/chat/sessions'),
  getHistory: (sessionId) => api.get(`/api/chat/history/${sessionId}`),
  newSession: () => api.post('/api/chat/new-session'),
};

// Profile & Recommendations
export const profileService = {
  getProfile: () => api.get('/api/profile'),
  extractProfile: (data) => api.post('/api/extract-profile', data),
  generateRecommendation: (data) => api.post('/api/generate-recommendation', data),
  getLatestRecommendation: () => api.get('/api/latest-recommendation'),
  getRecommendationHistory: () => api.get('/api/recommendation-history'),
};

export default api;
