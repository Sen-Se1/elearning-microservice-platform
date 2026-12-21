type ApiErrorItem = {
  msg?: unknown;
  message?: unknown;
  path?: string;
  param?: string;
};

type ApiErrorResponse = {
  message?: unknown;
  errors?: unknown;
  detail?: unknown;
};

const getResponseData = (error: unknown): ApiErrorResponse | null => {
  if (typeof error !== 'object' || error === null || !('response' in error)) return null;
  const response = (error as { response?: unknown }).response;
  if (typeof response !== 'object' || response === null || !('data' in response)) return null;
  const data = (response as { data?: unknown }).data;
  if (typeof data !== 'object' || data === null) return null;
  return data as ApiErrorResponse;
};

const looksLikeRawPayload = (value: unknown): boolean => {
  if (typeof value !== 'string') return false;
  const trimmed = value.trim();
  if (!trimmed) return false;
  if (!trimmed.startsWith('{') && !trimmed.startsWith('[')) return false;
  try {
    JSON.parse(trimmed);
    return true;
  } catch {
    return false;
  }
};

const readableString = (value: unknown): string | null => {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  if (!trimmed || looksLikeRawPayload(trimmed) || trimmed.length > 300) return null;
  return trimmed;
};

const getErrorItems = (data: ApiErrorResponse | null): ApiErrorItem[] => {
  if (!data) return [];
  const items = Array.isArray(data.errors) ? data.errors : data.detail;
  if (!Array.isArray(items)) return [];
  return items.filter(
    (item): item is ApiErrorItem => typeof item === 'object' && item !== null
  );
};

/**
 * Turns API error responses into a short, human-readable message.
 * Handles ApiError (`message`), express-validator (`errors[].msg`)
 * and FastAPI (`detail`) responses without ever returning raw JSON.
 */
export function getApiErrorMessage(error: unknown, fallback: string): string {
  const data = getResponseData(error);

  const message = readableString(data?.message);
  if (message) return message;

  const first = getErrorItems(data)[0];
  const fieldMessage = readableString(first?.msg) || readableString(first?.message);
  if (fieldMessage) return fieldMessage;

  const detail = readableString(data?.detail);
  if (detail) return detail;

  return fallback;
}

/** Returns every readable server-side error message, in response order. */
export function getApiErrorMessages(error: unknown, fallback: string): string[] {
  const data = getResponseData(error);
  const messages: string[] = [];

  for (const item of getErrorItems(data)) {
    const message = readableString(item.msg) || readableString(item.message);
    if (message && !messages.includes(message)) messages.push(message);
  }

  if (messages.length > 0) return messages;
  return [readableString(data?.message) || readableString(data?.detail) || fallback];
}

/** Maps server-side validation errors to form fields for inline display. */
export function getApiFieldErrors(error: unknown): Record<string, string> {
  const fieldErrors: Record<string, string> = {};

  for (const item of getErrorItems(getResponseData(error))) {
    const path = item.path || item.param;
    const message = readableString(item.msg) || readableString(item.message);
    if (path && message) fieldErrors[path] = message;
  }

  return fieldErrors;
}
