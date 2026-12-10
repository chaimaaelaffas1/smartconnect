// Vérifie la logique de src/utils/redirect.ts (recopiée ici en JavaScript pur).
// Usage (depuis frontend) :  node scripts\check-redirect.mjs
const safeRedirect = (target, fallback = "/app/dashboard") => {
  if (typeof target !== "string") return fallback;
  const startsInsideApp = target === "/app" || target.startsWith("/app/") || target.startsWith("/app?");
  const looksUnsafe =
    target.startsWith("//") ||
    target.includes("\\") ||
    /[\u0000-\u001f]/.test(target) ||
    /^[a-z][a-z0-9+.-]*:/i.test(target);
  return startsInsideApp && !looksUnsafe ? target : fallback;
};

const FALLBACK = "/app/dashboard";
const cases = [
  ["/app/tickets/3", "/app/tickets/3"],
  ["/app/tickets?status=open", "/app/tickets?status=open"],
  ["/app", "/app"],
  ["//evil.example", FALLBACK],
  ["https://evil.example", FALLBACK],
  ["javascript:alert(1)", FALLBACK],
  ["/\\evil.example", FALLBACK],        // un seul antislash : /\evil.example
  ["/login", FALLBACK],
  ["/app/\nX", FALLBACK],                // caractère de contrôle
  [undefined, FALLBACK],
  [42, FALLBACK],
];

let failures = 0;
for (const [input, expected] of cases) {
  const actual = safeRedirect(input);
  const ok = actual === expected;
  failures += ok ? 0 : 1;
  console.log(`${ok ? "OK    " : "ECHEC "} ${String(JSON.stringify(input)).padEnd(30)} -> ${actual}`);
}
console.log(failures === 0 ? "\nTout est bon." : `\n${failures} échec(s).`);
process.exit(failures === 0 ? 0 : 1);
