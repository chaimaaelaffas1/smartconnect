"""
Données de démonstration SmartConnect (TOUTES FICTIVES / SIMULÉES).

Usage (depuis backend, venv activé) :
    python -m app.db.seed            # remplit une base vide
    python -m app.db.seed --reset    # VIDE toutes les tables puis remplit
"""

import argparse
import calendar
import random
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.constants import InvoiceStatus, Role, SubscriptionStatus
from app.core.security import hash_password
from app.core.utils import add_months, first_day_of_month
from app.db.session import SessionLocal
from app.models import Invoice, Plan, Subscription, UsageRecord, User

# Générateur aléatoire à graine fixe : les données sont identiques à chaque exécution
RNG = random.Random(42)

ADMIN_PASSWORD = "Admin12345"  # démonstration uniquement !
DEMO_PASSWORD = "Demo12345"  # démonstration uniquement !
EMAIL_DOMAIN = "smartconnect.test"
OVERAGE_RATE_MAD_PER_GB = Decimal("10.00")  # prix fictif du Go hors forfait

FIRST_NAMES = [
    "Sara",
    "Yassine",
    "Salma",
    "Omar",
    "Imane",
    "Mehdi",
    "Khadija",
    "Anas",
    "Fatima",
    "Hamza",
    "Meryem",
    "Ayoub",
    "Aya",
    "Reda",
    "Zineb",
    "Ilyas",
    "Hajar",
    "Amine",
    "Nada",
    "Soufiane",
    "Loubna",
    "Karim",
    "Houda",
    "Walid",
]
LAST_NAMES = [
    "Benali",
    "El Amrani",
    "Bennani",
    "Alaoui",
    "Tazi",
    "Idrissi",
    "Chraibi",
    "Berrada",
    "Lahlou",
    "Fassi",
    "Ouazzani",
    "Skalli",
    "Sebti",
    "Mansouri",
    "Zniber",
    "Bouzid",
    "Rahmani",
    "Kettani",
    "Hajji",
    "Naciri",
    "Benjelloun",
    "Squalli",
    "Bouazza",
    "Cherkaoui",
]

# Forfaits FICTIFS (noms génériques, ne correspondent à aucune offre réelle)
PLANS = [
    {
        "name": "SmartConnect Start",
        "description": "Forfait d'entrée de gamme pour un usage léger.",
        "price": "49.00",
        "data": "2.00",
        "voice": 60,
        "sms": 50,
    },
    {
        "name": "SmartConnect Essentiel",
        "description": "Le forfait équilibré pour l'usage quotidien.",
        "price": "99.00",
        "data": "10.00",
        "voice": 200,
        "sms": 100,
    },
    {
        "name": "SmartConnect Confort",
        "description": "Plus de data et d'appels pour rester connecté.",
        "price": "149.00",
        "data": "25.00",
        "voice": 400,
        "sms": 200,
    },
    {
        "name": "SmartConnect Premium",
        "description": "Forfait grande consommation de données.",
        "price": "249.00",
        "data": "60.00",
        "voice": 1000,
        "sms": 500,
    },
    {
        "name": "SmartConnect Illimité Pro",
        "description": "Forfait professionnel à très gros volumes.",
        "price": "399.00",
        "data": "150.00",
        "voice": 3000,
        "sms": 1000,
    },
]

_used_phone_numbers: set[str] = set()


def new_phone_number() -> str:
    """Numéro fictif unique de la forme 06XXXXXXXX."""
    while True:
        number = f"06{RNG.randint(10000000, 99999999)}"
        if number not in _used_phone_numbers:
            _used_phone_numbers.add(number)
            return number


def reset_data(db: Session) -> None:
    """Vide toutes les tables de données (pas alembic_version) et remet les compteurs à 1."""
    db.execute(
        text(
            "TRUNCATE TABLE chat_messages, chat_sessions, kb_documents, "
            "ticket_status_history, ticket_messages, tickets, invoices, "
            "usage_records, subscriptions, plans, users RESTART IDENTITY CASCADE"
        )
    )
    db.commit()
    print("Tables vidées.")


def seed_users(db: Session) -> tuple[User, list[User], list[User]]:
    # Un mot de passe est haché UNE fois pour tous les comptes de démo (gain de temps).
    # En production, chaque utilisateur a son propre sel donc sa propre empreinte.
    admin_hash = hash_password(ADMIN_PASSWORD)
    demo_hash = hash_password(DEMO_PASSWORD)

    names = [
        f"{first} {last}"
        for first, last in zip(RNG.sample(FIRST_NAMES, 23), RNG.sample(LAST_NAMES, 23))
    ]

    admin = User(
        email=f"admin@{EMAIL_DOMAIN}",
        hashed_password=admin_hash,
        full_name="Administrateur SmartConnect",
        role=Role.ADMIN.value,
    )
    agents = [
        User(
            email=f"agent{i}@{EMAIL_DOMAIN}",
            hashed_password=demo_hash,
            full_name=names[i - 1],
            phone=new_phone_number(),
            role=Role.AGENT.value,
        )
        for i in range(1, 4)
    ]
    clients = [
        User(
            email=f"client{i}@{EMAIL_DOMAIN}",
            hashed_password=demo_hash,
            full_name=names[i + 2],
            role=Role.CLIENT.value,
        )
        for i in range(1, 21)
    ]
    db.add_all([admin, *agents, *clients])
    db.flush()  # envoie les INSERT pour obtenir les id, sans valider définitivement
    return admin, agents, clients


def seed_plans(db: Session) -> list[Plan]:
    plans = [
        Plan(
            name=p["name"],
            description=p["description"],
            monthly_price_mad=Decimal(p["price"]),
            data_gb=Decimal(p["data"]),
            voice_minutes=p["voice"],
            sms_count=p["sms"],
        )
        for p in PLANS
    ]
    db.add_all(plans)
    db.flush()
    return plans


def seed_subscriptions(
    db: Session, clients: list[User], plans: list[Plan]
) -> list[Subscription]:
    today = date.today()
    subscriptions: list[Subscription] = []

    for index, client in enumerate(clients):
        # Les 5 premiers clients ont 2 lignes, les autres 1
        plans_for_client = RNG.sample(plans, 2 if index < 5 else 1)
        for line, plan in enumerate(plans_for_client):
            number = new_phone_number()
            if line == 0:
                client.phone = number  # numéro principal affiché sur le profil
            subscriptions.append(
                Subscription(
                    user=client,
                    plan=plan,
                    phone_number=number,
                    # Un seul abonnement suspendu, pour avoir un cas de test
                    status=(
                        SubscriptionStatus.SUSPENDED.value
                        if index == 13
                        else SubscriptionStatus.ACTIVE.value
                    ),
                    start_date=today - timedelta(days=RNG.randint(240, 1000)),
                )
            )
    db.add_all(subscriptions)
    db.flush()
    return subscriptions


def seed_usage_and_invoices(
    db: Session, subscriptions: list[Subscription]
) -> tuple[int, int]:
    today = date.today()
    current_month = first_day_of_month(today)
    invoice_counter = 0
    usage_count = 0

    for subscription in subscriptions:
        plan = subscription.plan
        # "Habitude" du client : 25 % à 115 % de son forfait en moyenne
        intensity = RNG.uniform(0.25, 1.15)

        # offset 0 = mois courant ; -5 = il y a cinq mois
        for offset in range(-5, 1):
            month = add_months(current_month, offset)
            days_in_month = calendar.monthrange(month.year, month.month)[1]
            # Mois courant : consommation proportionnelle aux jours écoulés
            fraction = max(0.1, today.day / days_in_month) if offset == 0 else 1.0
            variation = RNG.uniform(0.8, 1.2)

            data_used = Decimal(
                f"{float(plan.data_gb) * intensity * variation * fraction:.2f}"
            )
            voice_used = int(
                plan.voice_minutes * min(1.0, intensity * variation) * fraction
            )
            sms_used = int(plan.sms_count * min(1.0, intensity * variation) * fraction)

            db.add(
                UsageRecord(
                    subscription=subscription,
                    period_month=month,
                    data_used_gb=data_used,
                    voice_used_minutes=voice_used,
                    sms_used=sms_used,
                    is_simulated=True,
                )
            )
            usage_count += 1

            # Facture seulement pour les mois CLOS (offset < 0)
            if offset < 0:
                overage_gb = max(Decimal("0"), data_used - plan.data_gb)
                amount = (
                    plan.monthly_price_mad + overage_gb * OVERAGE_RATE_MAD_PER_GB
                ).quantize(Decimal("0.01"))
                issued = add_months(month, 1)  # émise le 1er du mois suivant
                due_date = issued + timedelta(days=15)

                if due_date >= today:
                    status, paid_at = InvoiceStatus.PENDING.value, None
                elif RNG.random() < 0.85:
                    status = InvoiceStatus.PAID.value
                    paid_at = datetime.combine(
                        issued + timedelta(days=RNG.randint(1, 12)),
                        time(10, 0),
                        tzinfo=timezone.utc,
                    )
                else:
                    status, paid_at = InvoiceStatus.OVERDUE.value, None

                invoice_counter += 1
                db.add(
                    Invoice(
                        subscription=subscription,
                        invoice_number=f"INV-{issued.year}-{invoice_counter:06d}",
                        period_month=month,
                        amount_mad=amount,
                        status=status,
                        due_date=due_date,
                        paid_at=paid_at,
                        is_simulated=True,
                    )
                )

    db.flush()
    return usage_count, invoice_counter


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Remplit la base avec des données de démonstration."
    )
    parser.add_argument(
        "--reset", action="store_true", help="Vide les tables avant de remplir."
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.reset:
            reset_data(db)
        elif db.scalar(select(func.count()).select_from(User)):
            print(
                "La base contient déjà des utilisateurs. Relance avec --reset pour tout recréer."
            )
            return

        admin, agents, clients = seed_users(db)
        plans = seed_plans(db)
        subscriptions = seed_subscriptions(db, clients, plans)
        usage_count, invoice_count = seed_usage_and_invoices(db, subscriptions)
        db.commit()

    print("\nDonnées de démonstration créées :")
    print(f"  - 1 admin, {len(agents)} agents, {len(clients)} clients")
    print(f"  - {len(plans)} forfaits, {len(subscriptions)} abonnements")
    print(
        f"  - {usage_count} lignes de consommation, {invoice_count} factures (SIMULÉES)"
    )
    print("\nComptes de démonstration :")
    print(f"  admin   : admin@{EMAIL_DOMAIN}   / {ADMIN_PASSWORD}")
    print(f"  agents  : agent1@{EMAIL_DOMAIN} (…agent3) / {DEMO_PASSWORD}")
    print(f"  clients : client1@{EMAIL_DOMAIN} (…client20) / {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
