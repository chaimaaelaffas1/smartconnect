// VÉRIFICATION DE CONTRAT : ce fichier n'est jamais exécuté, seulement COMPILÉ.
// Si un type écrit à la main (index.ts) n'est plus compatible avec le schéma réellement publié
// par l'API (api.d.ts, généré), la compilation (npm run build) ÉCHOUE sur la ligne concernée.
import type { components } from "./api";
import type { Invoice, Plan, Ticket, User } from "./index";

type Schemas = components["schemas"];

/** Vaut `true` si une valeur de type A peut être utilisée partout où B est attendu ; sinon erreur de compilation. */
type Assignable<A, B> = A extends B ? true : never;

export const contract: [
  Assignable<User, Schemas["UserRead"]>,
  Assignable<Ticket, Schemas["TicketRead"]>,
  Assignable<Plan, Schemas["PlanRead"]>,
  Assignable<Invoice, Schemas["InvoiceRead"]>,
] = [true, true, true, true];
