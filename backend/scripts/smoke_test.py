"""
Test d'intégration de bout en bout de SmartConnect (« smoke test »).

Prérequis : API démarrée, base remplie par les seeds (python -m app.db.seed puis seed_tickets).
Usage (depuis backend, venv activé) :
    python scripts\\smoke_test.py
    python scripts\\smoke_test.py --base-url http://localhost:8000

⚠ Crée un compte et un ticket de test dans la base de développement.
"""

import argparse
import re
import sys
import uuid

import httpx

REFRESH_COOKIE = (
    "smartconnect_refresh"  # nom du cookie de rafraîchissement (REFRESH_COOKIE_NAME)
)


passed = 0
failed = 0


def section(title: str) -> None:
    print(f"\n--- {title}")


def check(name: str, condition: bool, info: str = "") -> None:
    """Enregistre un résultat de test."""
    global passed, failed
    if condition:
        passed += 1
        print(f"[OK]      {name}")
    else:
        failed += 1
        print(f"[ECHEC]   {name}  {info}")


def login(
    client: httpx.Client, email: str, password: str
) -> tuple[dict[str, str], dict]:
    """Se connecte (formulaire) et retourne (en-têtes d'autorisation, {jeton d'accès, valeur du cookie})."""
    response = client.post(
        "/api/v1/auth/login", data={"username": email, "password": password}
    )
    if response.status_code != 200:
        raise SystemExit(
            f"Connexion impossible pour {email} (HTTP {response.status_code}). "
            "Les seeds ont-ils été exécutés ?"
        )
    access_token = response.json()["access_token"]
    refresh_cookie = client.cookies.get(REFRESH_COOKIE)
    client.cookies.clear()  # chaque rôle utilise SON jeton d'accès : le client ne garde aucun cookie
    return {"Authorization": f"Bearer {access_token}"}, {
        "access_token": access_token,
        "refresh_cookie": refresh_cookie,
    }


def current_user_id(client: httpx.Client, headers: dict[str, str]) -> int:
    return client.get("/api/v1/auth/me", headers=headers).json()["id"]


def run(client: httpx.Client) -> None:
    # ------------------------------------------------------------------
    section("1. Santé de l'API")
    r = client.get("/health")
    check("GET /health -> 200", r.status_code == 200)
    r = client.get("/health/ready")
    check(
        "GET /health/ready -> 200 (base de données joignable)",
        r.status_code == 200,
        r.text,
    )
    check("l'en-tête X-Request-ID est présent", "x-request-id" in r.headers)

    # ------------------------------------------------------------------
    section("2. Authentification et messages d'erreur")
    admin_h, _ = login(client, "admin@smartconnect.test", "Admin12345")
    agent1_h, _ = login(client, "agent1@smartconnect.test", "Demo12345")
    agent2_h, _ = login(client, "agent2@smartconnect.test", "Demo12345")
    client1_h, client1_tokens = login(client, "client1@smartconnect.test", "Demo12345")
    client2_h, _ = login(client, "client2@smartconnect.test", "Demo12345")
    agent1_id = current_user_id(client, agent1_h)

    r = client.post(
        "/api/v1/auth/login",
        data={"username": "client1@smartconnect.test", "password": "mauvais"},
    )
    check("mauvais mot de passe -> 401", r.status_code == 401)
    check(
        "message générique",
        r.json().get("detail") == "Identifiants incorrects.",
        r.text,
    )

    r = client.get("/api/v1/tickets")
    check("sans jeton -> 401", r.status_code == 401)
    check(
        "message en français",
        r.json().get("detail") == "Authentification requise.",
        r.text,
    )

    r = client.get("/api/v1/users", headers=client1_h)
    check("un client sur /users -> 403", r.status_code == 403)

    r = client.get("/api/v1/inexistant")
    check("route inconnue -> 404", r.status_code == 404)
    check(
        "message 404 en français",
        r.json().get("detail") == "Ressource introuvable.",
        r.text,
    )

    # ------------------------------------------------------------------
    section("3. Validation (422) en français")
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "pas-un-email", "password": "motdepasse9", "full_name": "X"},
    )
    check("inscription invalide -> 422", r.status_code == 422)
    check("le mot de passe saisi n'est pas renvoyé", "motdepasse9" not in r.text)
    messages = (
        " ".join(item["msg"] for item in r.json()["detail"])
        if r.status_code == 422
        else ""
    )
    check(
        "messages en français",
        "Adresse e-mail invalide" in messages and "majuscule" in messages,
        messages,
    )

    r = client.get("/api/v1/tickets", headers=client1_h, params={"page_size": 500})
    check("page_size=500 -> 422", r.status_code == 422)

    # ------------------------------------------------------------------
    section("4. Inscription")
    email = f"smoke_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "email": email,
        "password": "Vert-Citron-2027x",
        "full_name": "Test Intégration",
        "phone": "0611223344",
        "role": "admin",  # tentative d'élévation de privilèges
    }
    r = client.post("/api/v1/auth/register", json=payload)
    check("inscription -> 201", r.status_code == 201, r.text)
    body = r.json() if r.status_code == 201 else {}
    check("le rôle demandé est ignoré (client)", body.get("role") == "client")
    check("aucun mot de passe dans la réponse", "password" not in r.text)
    r = client.post("/api/v1/auth/register", json=payload)
    check("e-mail déjà utilisé -> 409", r.status_code == 409)

    # ------------------------------------------------------------------
    section("5. Jetons et sessions")
    cookie_header = {"Cookie": f"{REFRESH_COOKIE}={client1_tokens['refresh_cookie']}"}
    r = client.post(
        "/api/v1/auth/refresh", headers={**cookie_header, "X-CSRF-Protection": "1"}
    )
    check("refresh avec le cookie -> 200", r.status_code == 200, r.text)
    if r.status_code == 200:
        new_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
        check(
            "le nouveau jeton d'accès fonctionne",
            client.get("/api/v1/auth/me", headers=new_headers).status_code == 200,
        )
    r = client.post("/api/v1/auth/refresh", headers=cookie_header)
    check("refresh sans l'en-tête de protection -> 403", r.status_code == 403)
    r = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {client1_tokens['refresh_cookie']}"},
    )
    check("un refresh token utilisé comme jeton d'accès -> 401", r.status_code == 401)

    # ------------------------------------------------------------------
    section("6. Cycle de vie d'un ticket")
    r = client.post(
        "/api/v1/tickets",
        headers=client1_h,
        json={
            "subject": "Test d'intégration facture",
            "description": "Le montant de ma facture est trop élevé, merci de vérifier ce montant dès que possible.",
        },
    )
    check("création du ticket -> 201", r.status_code == 201, r.text)
    if r.status_code != 201:
        return
    ticket = r.json()
    ticket_id = ticket["id"]
    check(
        "référence au format TCK-AAAA-NNNNNN",
        re.fullmatch(r"TCK-\d{4}-\d{6}", ticket["reference"]) is not None,
    )
    check("statut initial open", ticket["status"] == "open")
    check(
        "catégorie proposée : billing",
        ticket["category"] == "billing",
        ticket["category"],
    )

    base = f"/api/v1/tickets/{ticket_id}"
    check(
        "le propriétaire lit son ticket -> 200",
        client.get(base, headers=client1_h).status_code == 200,
    )
    check(
        "un autre client -> 404 (isolation)",
        client.get(base, headers=client2_h).status_code == 404,
    )

    r = client.patch(f"{base}/status", headers=agent1_h, json={"status": "resolved"})
    check("transition interdite open -> resolved : 409", r.status_code == 409, r.text)

    r = client.patch(f"{base}/status", headers=agent1_h, json={"status": "in_progress"})
    check("l'agent prend en charge -> 200", r.status_code == 200, r.text)
    check(
        "le ticket lui est assigné",
        r.status_code == 200 and r.json()["assigned_agent_id"] == agent1_id,
    )

    r = client.patch(
        f"{base}/status", headers=agent2_h, json={"status": "waiting_customer"}
    )
    check("un autre agent ne peut pas agir -> 403", r.status_code == 403, r.text)

    r = client.post(
        f"{base}/messages",
        headers=agent1_h,
        json={"content": "Note réservée au personnel", "is_internal": True},
    )
    check("note interne de l'agent -> 201", r.status_code == 201)
    r = client.post(
        f"{base}/messages",
        headers=client1_h,
        json={"content": "Je tente une note interne", "is_internal": True},
    )
    check("note interne d'un client -> 403", r.status_code == 403)
    r = client.get(f"{base}/messages", headers=client1_h)
    check(
        "le client ne voit pas les notes internes",
        r.status_code == 200 and all(not m["is_internal"] for m in r.json()),
    )
    r = client.get(f"{base}/messages", headers=agent1_h)
    check(
        "l'agent voit les notes internes",
        r.status_code == 200 and any(m["is_internal"] for m in r.json()),
    )

    r = client.patch(
        f"{base}/status", headers=agent1_h, json={"status": "waiting_customer"}
    )
    check("en attente du client -> 200", r.status_code == 200)
    r = client.post(
        f"{base}/messages",
        headers=client1_h,
        json={"content": "Voici les informations demandées."},
    )
    check("réponse du client -> 201", r.status_code == 201)
    r = client.get(base, headers=client1_h)
    check(
        "le ticket repasse automatiquement en in_progress",
        r.status_code == 200 and r.json()["status"] == "in_progress",
    )

    r = client.patch(f"{base}/status", headers=agent1_h, json={"status": "resolved"})
    check("résolution -> 200", r.status_code == 200)
    check(
        "resolved_at renseigné",
        r.status_code == 200 and r.json()["resolved_at"] is not None,
    )
    r = client.patch(f"{base}/status", headers=client1_h, json={"status": "closed"})
    check("clôture par le client -> 200", r.status_code == 200)
    r = client.post(
        f"{base}/messages",
        headers=client1_h,
        json={"content": "Message sur un ticket clôturé"},
    )
    check("message sur un ticket clôturé -> 409", r.status_code == 409)

    r = client.get(f"{base}/history", headers=client1_h)
    statuses = (
        [entry["new_status"] for entry in r.json()] if r.status_code == 200 else []
    )
    check(
        "l'historique contient la création et la clôture",
        statuses[:1] == ["open"] and statuses[-1:] == ["closed"],
        str(statuses),
    )

    # ------------------------------------------------------------------
    section("7. Statistiques")
    r = client.get("/api/v1/stats/overview", headers=admin_h)
    check("overview (admin) -> 200", r.status_code == 200)
    total = r.json()["total_tickets"] if r.status_code == 200 else -1
    check("au moins un ticket", total >= 1)
    r = client.get("/api/v1/stats/tickets-by-status", headers=admin_h)
    check(
        "la somme par statut = total",
        r.status_code == 200 and sum(i["count"] for i in r.json()) == total,
    )
    r = client.get("/api/v1/stats/tickets-by-category", headers=admin_h)
    check(
        "la somme par catégorie = total",
        r.status_code == 200 and sum(i["count"] for i in r.json()) == total,
    )
    r = client.get("/api/v1/stats/overview", headers=agent1_h)
    check("overview (agent) -> 403", r.status_code == 403)
    r = client.get("/api/v1/stats/tickets-per-day", headers=admin_h, params={"days": 3})
    check("days=3 -> 422", r.status_code == 422)
    # ------------------------------------------------------------------
    section("8. Chatbot (nécessite l'index de la base de connaissances)")
    r = client.post(
        "/api/v1/chat",
        headers=client1_h,
        timeout=180,
        json={"message": "Comment activer ma nouvelle carte SIM ?"},
    )
    check("POST /chat -> 200", r.status_code == 200, r.text[:200])
    if r.status_code == 200:
        chat = r.json()
        check(
            "réponse non vide et conversation créée",
            bool(chat["answer"]) and isinstance(chat["session_id"], int),
        )
        check(
            "la question du périmètre n'est pas un repli",
            chat["fallback"] is False,
            chat["answer"][:80],
        )
        check("des sources sont citées", len(chat["sources"]) >= 1)
        session_url = f"/api/v1/chat/sessions/{chat['session_id']}"
        check(
            "le propriétaire lit sa conversation",
            client.get(session_url, headers=client1_h).status_code == 200,
        )
        check(
            "un autre client -> 404",
            client.get(session_url, headers=client2_h).status_code == 404,
        )
    r = client.post(
        "/api/v1/chat",
        headers=client1_h,
        timeout=180,
        json={"message": "Donne-moi une recette de tajine au poulet"},
    )
    check(
        "question hors périmètre -> repli",
        r.status_code == 200 and r.json()["fallback"] is True,
    )
    r = client.post(
        "/api/v1/chat", headers=agent1_h, json={"message": "Bonjour, comment ça va ?"}
    )
    check("un agent sur /chat -> 403", r.status_code == 403)
    r = client.post("/api/v1/chat", headers=client1_h, json={"message": "x" * 1500})
    check("message trop long -> 422", r.status_code == 422)
    r = client.get("/api/v1/ai/status", headers=admin_h)
    check("/ai/status (admin) -> 200", r.status_code == 200)
    r = client.get("/api/v1/ai/status", headers=client1_h)
    check("/ai/status (client) -> 403", r.status_code == 403)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Test d'intégration de bout en bout de SmartConnect."
    )
    parser.add_argument(
        "--base-url", default="http://localhost:8000", help="Adresse de l'API"
    )
    args = parser.parse_args()

    print(f"Test d'intégration SmartConnect sur {args.base_url}")
    try:
        with httpx.Client(base_url=args.base_url, timeout=20) as client:
            run(client)
    except httpx.ConnectError:
        raise SystemExit(
            "API injoignable : démarre-la avec  uvicorn app.main:app --reload --port 8000"
        )

    print(f"\nRésultat : {passed} réussi(s), {failed} échec(s).")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
