/**
 * Базовый адрес API для `new URL(path, base)`.
 *
 * - пустое значение: тот же origin, запросы уходят через прокси Vite;
 * - относительное значение (например `/api`): считается от origin страницы,
 *   иначе `new URL` бросает исключение;
 * - абсолютный URL: используется как есть.
 */
export function resolveApiBase(value: string, origin = 'http://localhost:5173'): string {
  const base = value.trim();
  if (!base) return origin;
  return new URL(base, origin).toString();
}
