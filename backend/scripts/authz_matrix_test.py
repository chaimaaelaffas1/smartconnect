"""
Test automatique de la MATRICE DES PERMISSIONS : appelle TOUTES les routes de l'API avec chaque rôle
(anonyme, client, agent, admin) et compare le résultat à la matrice déclarée ci-dessous.

Toute route de l'API absente de la matrice FAIT ÉCHOUER le test (principe « sûr par défaut »).

Prérequis : API démarrée en DÉVELOPPEMENT (/openapi.json accessible), seeds exécutés.
Usage (depuis backend, venv activé) :
    python scripts\\authz_matrix_test.py
Aucune donnée n'est modifiée : les identifiants envoyés (999999999) n'existent pas, les corps sont vides.
(Seule exception volontaire : POST /auth/logout-all, exécuté en dernier, révoque les sessions de test.)
"""
import argparse
import re
import sys
import time

import httpx

REFRESH_COOKIE = "smartconnect_refresh"

ALL = {"anonymous", "client", "agent", "admin"}
AUTH = {"client", "agent", "admin"}
CLIENT = {"client"}
STAFF = {"agent", "admin"}
ADMIN = {"admin"}
CLIENT_ADMIN = {"client", "admin"}
SKIP = "skip"  # routes à cookie + en-tête CSRF : testées dans security_test.py

# (méthode, chemin tel que publié par OpenAPI) -> rôles autorisés
MATRIX: dict[tuple[str, str], object] = {
    # --- Système ---
    ("GET", "/health"): ALL,
    ("GET", "/health/ready"): ALL,
    # --- Authentification ---
    ("POST", "/api/v1/auth/register"): ALL,
    ("POST", "/api/v1/auth/login"): ALL,
    ("POST", "/api/v1/auth/refresh"): SKIP,
    ("POST", "/api/v1/auth/logout"): SKIP,
    ("POST", "/api/v1/auth/logout-all"): AUTH,
    ("GET", "/api/v1/auth/me"): AUTH,
    ("PATCH", "/api/v1/auth/me"): AUTH,
    ("POST", "/api/v1/auth/change-password"): AUTH,
    # --- Utilisateurs ---
    ("GET", "/api/v1/users"): ADMIN,
    ("POST", "/api/v1/users"): ADMIN,
    ("GET", "/api/v1/users/{user_id}"): ADMIN,
    ("PATCH", "/api/v1/users/{user_id}"): ADMIN,
    # --- Forfaits, abonnements, consommation, factures ---
    ("GET", "/api/v1/plans"): AUTH,
    ("POST", "/api/v1/plans"): ADMIN,
    ("PATCH", "/api/v1/plans/{plan_id}"): ADMIN,
    ("GET", "/api/v1/subscriptions/me"): CLIENT,
    ("GET", "/api/v1/subscriptions"): ADMIN,
    ("POST", "/api/v1/subscriptions"): ADMIN,
    ("PATCH", "/api/v1/subscriptions/{subscription_id}"): ADMIN,
    ("GET", "/api/v1/usage/me"): CLIENT,
    ("GET", "/api/v1/usage/me/history"): CLIENT,
    ("GET", "/api/v1/invoices/me"): CLIENT,
    ("GET", "/api/v1/invoices/{invoice_id}"): CLIENT_ADMIN,
    ("PATCH", "/api/v1/invoices/{invoice_id}/status"): ADMIN,
    # --- Tickets ---
    ("POST", "/api/v1/tickets"): CLIENT,
    ("GET", "/api/v1/tickets"): AUTH,
    ("GET", "/api/v1/tickets/{ticket_id}"): AUTH,
    ("GET", "/api/v1/tickets/{ticket_id}/messages"): AUTH,
    ("POST", "/api/v1/tickets/{ticket_id}/messages"): AUTH,
    ("PATCH", "/api/v1/tickets/{ticket_id}/status"): AUTH,
    ("PATCH", "/api/v1/tickets/{ticket_id}/assign"): STAFF,
    ("PATCH", "/api/v1/tickets/{ticket_id}/category"): STAFF,
    ("GET", "/api/v1/tickets/{ticket_id}/history"): AUTH,
    # --- IA ---
    ("POST", "/api/v1/ai/classify"): AUTH,
    ("GET", "/api/v1/ai/status"): ADMIN,
    ("POST", "/api/v1/chat"): CLIENT,
    ("GET", "/api/v1/chat/sessions"): CLIENT,
    ("GET", "/api/v1/chat/sessions/{session_id}"): CLIENT,
    ("DELETE", "/api/v1/chat/sessions/{session_id}"): CLIENT,
    ("GET", "/api/v1/kb/documents"): ADMIN,
    ("POST", "/api/v1/kb/documents"): ADMIN,
    ("DELETE", "/api/v1/kb/documents/{document_id}"): ADMIN,
    ("POST", "/api/v1/kb/reindex"): ADMIN,
    # --- Statistiques ---
    ("GET", "/api/v1/stats/overview"): ADMIN,
    ("GET", "/api/v1/stats/tickets-by-status"): ADMIN,
    ("GET", "/api/v1/stats/tickets-by-category"): ADMIN,
    ("GET", "/api/v1/stats/tickets-per-day"): ADMIN,
    ("GET", "/api/v1/stats/agents-workload"): ADMIN,
}

# Routes dont l'exécution a un effet de bord : lancées EN DERNIER
RUN_LAST = {("POST", "/api/v1/auth/logout-all")}

ACCOUNTS = {
    "client": ("client1@smartconnect.test", "Demo12345"),
    "agent": ("agent1@smartconnect.test", "Demo12345"),
    "admin": ("admin@smartconnect.test", "Admin12345"),
}
ROLES = ["anonymous", "client", "agent", "admin"]
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def build_url(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "999999999", path)  # identifiant inexistant : aucun effet de bord


def login_all(client: httpx.Client) -> dict[str, dict[str, str]]:
    headers: dict[str, dict[str, str]] = {"anonymous": {}}
    for role, (email, password) in ACCOUNTS.items():
        response = client.post("/api/v1/auth/login", data={"username": email, "password": password})
        if response.status_code != 200:
            raise SystemExit(f"Connexion impossible pour {email} (HTTP {response.status_code}). Seeds exécutés ?")
        headers[role] = {"Authorization": f"Bearer {response.json()['access_token']}"}
        client.cookies.clear()
    return headers


def call(client: httpx.Client, method: str, path: str, headers: dict[str, str]) -> int:
    kwargs: dict = {"headers": headers}
    if method in {"POST", "PATCH", "PUT"}:
        kwargs["json"] = {}
    for _ in range(3):  # la limite globale peut répondre 429 : on patiente puis on réessaie
        response = client.request(method, build_url(path), **kwargs)
        if response.status_code != 429:
            return response.status_code
        time.sleep(min(int(response.headers.get("retry-after", "5")), 65))
    return 429


def evaluate(role: str, allowed: set[str], status: int) -> bool:
    if role in allowed:
        return status not in (401, 403) and status < 500
    return status == (401 if role == "anonymous" else 403)


def main() -> None:
    parser = argparse.ArgumentParser(description="Test de la matrice des permissions.")
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()

    with httpx.Client(base_url=args.base_url, timeout=60) as client:
        try:
            spec = client.get("/openapi.json").json()
        except (httpx.ConnectError, ValueError):
            raise SystemExit("API injoignable (ou /openapi.json désactivé : lance l'API en mode développement).")

        published = {
            (method.upper(), path)
            for path, item in spec["paths"].items()
            for method in item
            if method in HTTP_METHODS
        }
        undeclared = sorted(published - set(MATRIX))
        stale = sorted(set(MATRIX) - published)

        headers = login_all(client)
        failures = 0
        print(f"{len(published)} routes publiées, {len(MATRIX)} déclarées dans la matrice.\n")
        print(f"{'route':58} {'anonyme':>8} {'client':>7} {'agent':>6} {'admin':>6}")

        operations = sorted(set(MATRIX) & published, key=lambda op: (op in RUN_LAST, op[1], op[0]))
        for method, path in operations:
            allowed = MATRIX[(method, path)]
            if allowed == SKIP:
                print(f"{method:6}{path:52} {'(testée dans security_test.py)':>30}")
                continue
            cells = []
            for role in ROLES:
                status = call(client, method, path, headers[role])
                ok = evaluate(role, allowed, status)  # type: ignore[arg-type]
                failures += 0 if ok else 1
                cells.append(f"{status}{'' if ok else ' !!'}")
            print(f"{method:6}{path:52} {cells[0]:>8} {cells[1]:>7} {cells[2]:>6} {cells[3]:>6}")

    print()
    if undeclared:
        failures += len(undeclared)
        print("ROUTES NON DÉCLARÉES dans la matrice (décide qui peut les appeler, puis ajoute-les) :")
        for method, path in undeclared:
            print(f"  [ECHEC] {method} {path}")
    if stale:
        print("Entrées de la matrice sans route correspondante (à supprimer) :")
        for method, path in stale:
            print(f"  [ATTENTION] {method} {path}")

    print(f"\nRésultat : {failures} écart(s) ('!!' = comportement différent de la matrice).")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
