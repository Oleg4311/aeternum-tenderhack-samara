// Backend называет поля КС session_*, а форма КС ожидает ks_*.

const SESSION_TO_KS: Record<string, string> = {
  session_name: 'ks_name',
  session_amount: 'ks_amount',
  session_created_date: 'ks_date',
  law_basis: 'law_type',
};

export function fromSessionFields(data: object | null | undefined): Record<string, any> {
  const out: Record<string, any> = {};
  for (const [key, value] of Object.entries(data ?? {})) {
    out[SESSION_TO_KS[key] ?? key] = value;
  }
  return out;
}

export function toKsFieldNames(fields: string[] | null | undefined): string[] {
  return (fields ?? []).map((f) => SESSION_TO_KS[f] ?? f);
}
