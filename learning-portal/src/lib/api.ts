import axios from 'axios';
import Cookies from 'js-cookie';
import { getGatewayBaseUrl } from './utils';

// All API calls route through the API gateway (nginx) so the browser can reach them
// without exposing individual service ports.
const GATEWAY_URL = getGatewayBaseUrl();

const USER_SERVICE_URL = `${GATEWAY_URL}/api/v1/users`;
const COURSE_SERVICE_URL = `${GATEWAY_URL}/api/v1`;
const ANALYTICS_SERVICE_URL = `${GATEWAY_URL}`;
const AI_SERVICE_URL = `${GATEWAY_URL}/api/v1/tutor`;

// Base axios instance with interceptors (for protected routes)
const createInstance = (baseURL: string) => {
  const instance = axios.create({
    baseURL,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  instance.interceptors.request.use(
    (config) => {
      const token = Cookies.get('auth_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    },
    (error) => Promise.reject(error)
  );

  return instance;
};

// Public axios instance (for public routes like login/register/verify-email)
const createPublicInstance = (baseURL: string) => {
  return axios.create({
    baseURL,
    headers: {
      'Content-Type': 'application/json',
    },
  });
};

export const userApi = createInstance(USER_SERVICE_URL);
export const userPublicApi = createPublicInstance(USER_SERVICE_URL);

export const courseApi = createInstance(COURSE_SERVICE_URL);
export const coursePublicApi = createPublicInstance(COURSE_SERVICE_URL);

export const analyticsApi = createInstance(ANALYTICS_SERVICE_URL);
export const aiApi = createInstance(AI_SERVICE_URL);

// Helper for multipart/form-data (used for thumbnails/lessons)
export const courseApiMultipart = axios.create({
  baseURL: COURSE_SERVICE_URL,
  headers: {
    'Content-Type': 'multipart/form-data',
  },
});

courseApiMultipart.interceptors.request.use((config) => {
  const token = Cookies.get('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});
