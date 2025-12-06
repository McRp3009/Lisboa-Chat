// Mock Authentication Service
// This will be replaced with real API calls when backend is ready

export interface RegisterRequest {
  email: string;
  password: string;
  name: string;
}

export interface RegisterResponse {
  message: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  // token: string;
  user: {
    email: string;
    id: string;
    name: string;
  };
  access_token: string;
  token_type: string;
}

export interface ApiError {
  message: string;
  status: number;
}

// Configuration for easy backend integration
export const API_CONFIG = {
  USE_REAL_API: true,

  // Backend API endpoints
  ENDPOINTS: {
    REGISTER: '/register',
    LOGIN: '/login',
    FORGOT_PASSWORD: '/auth/forgot-password',
    VALIDATE_TOKEN: '/verify-token',
    LOGOUT: '/logout'
  },

  BASE_URL: '/api'

};

export const authService = {

  async register(userInfo: RegisterRequest): Promise<void> {
    console.log('Registering user:', JSON.stringify(userInfo));
    console.log('Using API endpoint:', `${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.REGISTER}`); // .../regsiter
    const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.REGISTER}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(userInfo),
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || 'Registration failed');
    }
  },

  async login(credentials: LoginRequest): Promise<LoginResponse> {
    const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.LOGIN}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(credentials),
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || 'Login failed');
    }

    const data = await response.json();
    if (data.access_token) {
      localStorage.setItem('token', data.access_token);
    }

    return data;
  },

  async validateToken(token: string): Promise<{ user: LoginResponse['user'] } | null> {
    try {
    const response = await fetch(`${API_CONFIG.BASE_URL}/me`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      });
      if (!response.ok) {
        console.error('Token validation failed with status:', response.status);
        return null;
      }
      return await response.json();
    } catch (error) {
      console.error('Error validating token:', error);
      return null;
    }
  },

  // Verify if token is valid before making requests
  async makeAuthenticatedRequest(url: string, options: RequestInit = {}): Promise<Response> {
    const token = localStorage.getItem('token');

    const response = await fetch(url, {
      ...options,
      headers: {
        ...options.headers,
        'Authorization': token ? `Bearer ${token}` : '',
        'Content-Type': 'application/json',
      },
    });

    // If 401, token expired or invalid, redirect to login
    if (response.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }

    return response;
  },

  async forgotPassword(email: string): Promise<void> {
    const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.FORGOT_PASSWORD}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email }),
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || 'Failed to send reset email');
    }
  }
};

