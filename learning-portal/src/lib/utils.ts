import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * Resolve the API gateway base URL for browser or server environments.
 * Behind the nginx gateway (any port other than Next.js dev port 3000),
 * relative same-origin paths work regardless of host/IP without rebuilding.
 */
export function getGatewayBaseUrl(): string {
  const envUrl = process.env.NEXT_PUBLIC_GATEWAY_URL?.replace(/\/$/, '');
  if (typeof window !== 'undefined') {
    if (window.location.port !== '3000') {
      return '';
    }
    return envUrl || 'http://localhost';
  }
  return process.env.INTERNAL_GATEWAY_URL?.replace(/\/$/, '') || 'http://api-gateway:8000';
}

export function getMediaUrl(url?: string | null, fallback?: string) {
  const defaultFallback = 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=800&q=80';
  if (!url) return fallback || defaultFallback;
  if (url.startsWith('data:')) {
    return url;
  }

  const baseUrl = getGatewayBaseUrl();

  // If URL is already absolute, rewrite course-service :8001 host to gateway so the browser can reach it
  if (url.startsWith('http://') || url.startsWith('https://')) {
    try {
      const u = new URL(url);
      if (u.port === '8001') {
        return `${baseUrl}${u.pathname}${u.search}`;
      }
      return url;
    } catch {
      return url;
    }
  }

  // Relative path — prepend base URL
  return `${baseUrl}/${url.replace(/^\//, '')}`;
}
