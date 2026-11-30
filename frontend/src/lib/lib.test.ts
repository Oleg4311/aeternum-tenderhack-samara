import { describe, expect, it } from 'vitest';
import { resolveApiBase } from './apiBase';
import { fromSessionFields, toKsFieldNames } from './fields';
import { determineFormType, routeResponse } from './routing';

describe('resolveApiBase', () => {
  it('uses the page origin when empty', () => {
    expect(resolveApiBase('', 'http://localhost:3000')).toBe('http://localhost:3000');
  });

  it('makes a relative base usable in new URL', () => {
    const base = resolveApiBase('/api', 'http://localhost:3000');
    expect(new URL('/user/search', base).toString()).toBe('http://localhost:3000/user/search');
  });

  it('keeps an absolute URL', () => {
    expect(resolveApiBase('http://backend:8000', 'http://x')).toBe('http://backend:8000/');
  });
});

describe('routing', () => {
  it.each([
    ['create_contract_ready_to_create', 'create_contract', 'form', 'contract'],
    ['create_ks_needs_more_info', 'create_ks', 'form', 'ks'],
    ['create_zakupka_needs_more_info', 'create_zakupka', 'form', 'procurement'],
    ['create_company_ready_to_create', 'create_company_profile', 'form', 'company'],
  ])('%s opens the matching form', (type, intent, route, form) => {
    expect(routeResponse(type, intent)).toBe(route);
    expect(determineFormType(type, intent)).toBe(form);
  });

  it('shows search results, including empty ones', () => {
    expect(routeResponse('search_no_results', 'search_docs')).toBe('results');
    expect(routeResponse('company_search_results', 'search_company')).toBe('results');
  });

  it('shows help and falls back for unknown answers', () => {
    expect(routeResponse('help_response', 'help')).toBe('help');
    expect(routeResponse('something', 'unknown')).toBe('fallback');
  });
});

describe('KS field names', () => {
  it('maps backend session fields to form fields', () => {
    expect(fromSessionFields({ session_name: 'A', session_amount: '5', customer_name: 'B' })).toEqual({
      ks_name: 'A',
      ks_amount: '5',
      customer_name: 'B',
    });
    expect(toKsFieldNames(['session_amount', 'customer_inn'])).toEqual(['ks_amount', 'customer_inn']);
    expect(fromSessionFields(undefined)).toEqual({});
  });
});
