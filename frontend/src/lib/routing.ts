// Правила выбора экрана по ответу backend (вынесены из App.tsx без изменения логики).

export type FormType = 'contract' | 'ks' | 'company' | 'procurement';
export type Route = 'form' | 'results' | 'help' | 'fallback';

const CREATE_TYPES = [
  'create_contract',
  'create_ks',
  'create_company',
  'create_procurement',
  'create_zakupka',
  'needs_more_info',
  'ready_to_create',
];

const CREATE_INTENTS = [
  'create_contract',
  'create_ks',
  'create_company_profile',
  'create_procurement',
  'create_zakupka',
];

// Функция определения типа формы по ответу API
export function determineFormType(responseType?: string, intent?: string): FormType {
  if (responseType) {
    if (responseType.includes('contract')) return 'contract';
    if (responseType.includes('ks') || responseType.includes('session')) return 'ks';
    if (responseType.includes('company')) return 'company';
    if (responseType.includes('procurement') || responseType.includes('zakupka')) return 'procurement';
  }

  if (intent === 'create_ks') return 'ks';
  if (intent === 'create_company_profile') return 'company';
  if (intent === 'create_procurement' || intent === 'create_zakupka') return 'procurement';

  return 'contract'; // По умолчанию
}

export function routeResponse(responseType?: string, intent?: string): Route {
  const t = responseType ?? '';

  // Проверяем, нужно ли открыть форму создания
  if (t && CREATE_TYPES.some((x) => t.includes(x))) return 'form';
  if (intent && CREATE_INTENTS.includes(intent)) return 'form';

  // Проверяем, это результаты поиска
  if (
    t &&
    (t.includes('search_') ||
      t.includes('company_search') ||
      t.includes('company_found') ||
      intent === 'search_docs' ||
      intent === 'search_company')
  ) {
    return 'results';
  }

  // Проверяем, это запрос справки
  if (t && (t.includes('help_response') || intent === 'help')) return 'help';

  return 'fallback';
}
