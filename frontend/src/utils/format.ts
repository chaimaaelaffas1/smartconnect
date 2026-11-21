// Formatage à la française avec l'API Intl (intégrée au navigateur, gratuite).

const dateFormatter = new Intl.DateTimeFormat("fr-FR", {
  day: "2-digit",
  month: "short",
  year: "numeric",
});
const dateTimeFormatter = new Intl.DateTimeFormat("fr-FR", {
  day: "2-digit",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});
const dayShortFormatter = new Intl.DateTimeFormat("fr-FR", { day: "2-digit", month: "short" });
const monthLongFormatter = new Intl.DateTimeFormat("fr-FR", { month: "long", year: "numeric" });
const monthShortFormatter = new Intl.DateTimeFormat("fr-FR", { month: "short", year: "2-digit" });
const madFormatter = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "MAD" });

export function formatDate(value: string | null | undefined): string {
  return value ? dateFormatter.format(new Date(value)) : "—";
}

export function formatDateTime(value: string | null | undefined): string {
  return value ? dateTimeFormatter.format(new Date(value)) : "—";
}

export function formatDayShort(value: string): string {
  return dayShortFormatter.format(new Date(value));
}

export function formatMonth(value: string): string {
  return monthLongFormatter.format(new Date(value));
}

export function formatMonthShort(value: string): string {
  return monthShortFormatter.format(new Date(value));
}

export function formatMad(value: number): string {
  return madFormatter.format(value);
}

/** Nombre avec séparateur français et un nombre fixe de décimales. 6.2 -> "6,2" */
export function formatNumber(value: number, decimals = 0): string {
  return value.toLocaleString("fr-FR", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

/** 0.923 -> "92,3 %" */
export function formatPercent(ratio: number): string {
  return `${formatNumber(ratio * 100, 1)} %`;
}
