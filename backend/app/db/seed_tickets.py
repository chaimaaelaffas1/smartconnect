"""
Tickets de démonstration (FICTIFS).

Usage (depuis backend, venv activé) :
    python -m app.db.seed             # d'abord : utilisateurs, forfaits...
    python -m app.db.seed_tickets     # puis : tickets (60 par défaut)
    python -m app.db.seed_tickets --count 100 --reset
"""

import argparse
import random
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.constants import CategorySource, Role, TicketCategory, TicketStatus
from app.core.utils import utcnow
from app.db.session import SessionLocal
from app.models import Ticket, TicketMessage, TicketStatusHistory, User
from app.services.priority import compute_priority

RNG = random.Random(2027)

# (sujet, description) par catégorie — textes fictifs
TEMPLATES: dict[str, list[tuple[str, str]]] = {
    TicketCategory.BILLING.value: [
        (
            "Facture trop élevée ce mois-ci",
            "Le montant de ma facture est de 450 DH alors que mon forfait est à 149 DH. Merci de vérifier ce montant.",
        ),
        (
            "Double prélèvement constaté",
            "J'ai remarqué un double prélèvement sur ma facture du mois dernier. Je demande le remboursement du montant en trop.",
        ),
        (
            "Frais inconnus sur ma facture",
            "Ma facture contient des frais que je ne reconnais pas. Pouvez-vous m'expliquer le détail de ces frais ?",
        ),
        (
            "Facture non reçue",
            "Je n'ai pas reçu ma facture ce mois-ci et je ne connais pas le solde à payer. Merci de me la renvoyer.",
        ),
    ],
    TicketCategory.MOBILE_NETWORK.value: [
        (
            "Aucun signal dans mon quartier",
            "Depuis hier soir, je n'ai plus aucun signal réseau chez moi. Les appels et la 4G ne fonctionnent plus du tout.",
        ),
        (
            "Coupure fréquente des appels",
            "Mes appels se coupent après quelques minutes. La couverture réseau est très mauvaise dans mon immeuble.",
        ),
        (
            "Internet mobile très lent",
            "Ma connexion 4G est extrêmement lente depuis une semaine, je n'arrive pas à charger une simple page.",
        ),
        (
            "SMS non reçus",
            "Je ne reçois plus les SMS de ma banque depuis trois jours. Le problème semble venir du réseau mobile.",
        ),
    ],
    TicketCategory.INTERNET_FIBER.value: [
        (
            "Fibre coupée depuis ce matin",
            "Ma connexion fibre est coupée depuis ce matin. La box affiche un voyant rouge et le wifi ne fonctionne plus.",
        ),
        (
            "Débit internet très faible",
            "Le débit de ma fibre est bien inférieur à ce que prévoit mon offre. Je n'obtiens que quelques Mbps.",
        ),
        (
            "Demande de rendez-vous technicien",
            "Je souhaite planifier l'intervention d'un technicien pour l'installation de ma box fibre à mon domicile.",
        ),
        (
            "Wifi instable",
            "Mon wifi se déconnecte plusieurs fois par jour. J'ai redémarré la box sans aucun résultat.",
        ),
    ],
    TicketCategory.PLAN_OFFER.value: [
        (
            "Changement de forfait",
            "Je souhaite passer à un forfait avec plus de data. Quelles offres sont disponibles et à quel prix ?",
        ),
        (
            "Résiliation de mon abonnement",
            "Je voudrais résilier mon abonnement à la fin du mois. Quelle est la procédure à suivre ?",
        ),
        (
            "Promotion non appliquée",
            "La promotion annoncée sur mon offre n'a pas été appliquée sur ma ligne. Merci de régulariser ma situation.",
        ),
        (
            "Option appels internationaux",
            "Je voudrais activer une option d'appels internationaux sur mon forfait. Comment faire ?",
        ),
    ],
    TicketCategory.SIM_ACTIVATION.value: [
        (
            "Carte SIM non activée",
            "J'ai reçu ma nouvelle carte SIM mais elle ne s'active pas malgré plusieurs tentatives.",
        ),
        (
            "Code PUK demandé",
            "Ma carte SIM est bloquée et demande un code PUK que je n'ai pas. Comment le récupérer ?",
        ),
        (
            "Portabilité de mon numéro",
            "Je souhaite conserver mon numéro en changeant d'opérateur. Quelle est la démarche de portabilité ?",
        ),
        (
            "Remplacement de SIM perdue",
            "J'ai perdu ma carte SIM et je veux la faire remplacer en gardant mon numéro actuel.",
        ),
    ],
    TicketCategory.CUSTOMER_SERVICE.value: [
        (
            "Mauvais accueil en boutique",
            "Le conseiller en boutique a été impoli et n'a pas voulu m'aider. Je ne suis pas satisfait de l'accueil.",
        ),
        (
            "Aucune réponse du service client",
            "J'ai contacté le service client trois fois sans obtenir aucune réponse. L'attente est beaucoup trop longue.",
        ),
        (
            "Demande de rappel non honorée",
            "On m'avait promis un rappel sous 48 heures et personne ne m'a contacté depuis une semaine.",
        ),
    ],
    TicketCategory.OTHER.value: [
        (
            "Question générale sur mon compte",
            "Je voudrais savoir comment mettre à jour mes informations personnelles sur mon compte client.",
        ),
        (
            "Suggestion d'amélioration",
            "Je propose d'ajouter une notification pour prévenir quand je m'approche de la limite de mon forfait.",
        ),
    ],
}

CATEGORY_WEIGHTS = {
    TicketCategory.BILLING.value: 25,
    TicketCategory.MOBILE_NETWORK.value: 18,
    TicketCategory.INTERNET_FIBER.value: 17,
    TicketCategory.PLAN_OFFER.value: 15,
    TicketCategory.SIM_ACTIVATION.value: 10,
    TicketCategory.CUSTOMER_SERVICE.value: 10,
    TicketCategory.OTHER.value: 5,
}

STATUS_WEIGHTS = {
    TicketStatus.OPEN.value: 20,
    TicketStatus.IN_PROGRESS.value: 25,
    TicketStatus.WAITING_CUSTOMER.value: 12,
    TicketStatus.RESOLVED.value: 20,
    TicketStatus.CLOSED.value: 23,
}

# Parcours de statuts cohérent avec les transitions autorisées
PATHS: dict[str, list[str]] = {
    "open": ["open"],
    "in_progress": ["open", "in_progress"],
    "waiting_customer": ["open", "in_progress", "waiting_customer"],
    "resolved": ["open", "in_progress", "resolved"],
    "closed": ["open", "in_progress", "resolved", "closed"],
}

# Ancienneté (en jours) du ticket selon son statut final : plus il est avancé, plus il est ancien
AGE_RANGE_DAYS: dict[str, tuple[float, float]] = {
    "open": (0.1, 20),
    "in_progress": (0.5, 25),
    "waiting_customer": (1, 30),
    "resolved": (3, 40),
    "closed": (5, 45),
}

AGENT_REPLIES = [
    "Bonjour, nous avons bien reçu votre demande et nous l'examinons.",
    "Nous avons transmis votre dossier au service concerné, nous revenons vers vous rapidement.",
    "Une vérification est en cours sur votre ligne, merci de votre patience.",
]
AGENT_QUESTIONS = [
    "Pouvez-vous nous communiquer le numéro de la ligne concernée et la date du problème ?",
    "Pourriez-vous nous envoyer plus de détails afin de poursuivre l'analyse ?",
]
AGENT_RESOLUTIONS = [
    "Le problème est résolu de notre côté. N'hésitez pas à nous recontacter si besoin.",
    "Une régularisation a été effectuée sur votre dossier. Merci de nous confirmer que tout est en ordre.",
]
CUSTOMER_REPLIES = [
    "Merci pour votre retour, voici les informations demandées : ligne principale, problème depuis 3 jours.",
    "Bonjour, je confirme les détails. J'attends votre retour.",
]
CUSTOMER_THANKS = [
    "Merci, le problème est bien réglé.",
    "Merci pour votre aide, tout fonctionne.",
]
INTERNAL_NOTES = [
    "Vérifié dans le système : incident confirmé, escalade au niveau 2.",
    "Client cordial. Dossier à surveiller jusqu'à confirmation.",
]


def reset_tickets(db: Session) -> None:
    db.execute(
        text(
            "TRUNCATE TABLE ticket_status_history, ticket_messages, tickets RESTART IDENTITY CASCADE"
        )
    )
    db.commit()
    print("Tickets supprimés.")


def build_ticket(db: Session, customers: list[User], agents: list[User]) -> Ticket:
    now = utcnow()
    category = RNG.choices(
        list(CATEGORY_WEIGHTS), weights=list(CATEGORY_WEIGHTS.values())
    )[0]
    subject, description = RNG.choice(TEMPLATES[category])
    final_status = RNG.choices(
        list(STATUS_WEIGHTS), weights=list(STATUS_WEIGHTS.values())
    )[0]
    path = PATHS[final_status]
    customer = RNG.choice(customers)
    agent = RNG.choice(agents) if final_status != "open" else None

    # Dates croissantes : une par étape du parcours
    low, high = AGE_RANGE_DAYS[final_status]
    created_at = now - timedelta(days=RNG.uniform(low, high))
    times = [created_at]
    for _ in path[1:]:
        times.append(min(times[-1] + timedelta(hours=RNG.uniform(1, 36)), now))

    # ~8 % de catégories "corrigées par un humain" (simulent des erreurs de l'IA)
    corrected = RNG.random() < 0.08
    confidence = RNG.uniform(0.40, 0.60) if corrected else RNG.uniform(0.55, 0.97)
    text_for_priority = f"{subject}. {description}"

    ticket = Ticket(
        reference=f"TMP-{RNG.getrandbits(48):012x}",
        customer_id=customer.id,
        assigned_agent_id=agent.id if agent else None,
        subject=subject,
        description=description,
        category=category,
        category_source=(
            CategorySource.MANUAL.value if corrected else CategorySource.AI.value
        ),
        ai_confidence=Decimal(f"{confidence:.3f}"),
        priority=compute_priority(text_for_priority, category),
        status=final_status,
        created_at=created_at,
        updated_at=times[-1],
        resolved_at=(times[path.index("resolved")] if "resolved" in path else None),
    )
    db.add(ticket)
    db.flush()
    ticket.reference = f"TCK-{created_at.year}-{ticket.id:06d}"

    # Historique : une ligne par étape
    for index, status in enumerate(path):
        db.add(
            TicketStatusHistory(
                ticket_id=ticket.id,
                old_status=path[index - 1] if index > 0 else None,
                new_status=status,
                changed_by=customer.id if index == 0 else agent.id,
                changed_at=times[index],
            )
        )

    # Messages cohérents avec le parcours
    def message(author: User, content: str, when, internal: bool = False) -> None:
        db.add(
            TicketMessage(
                ticket_id=ticket.id,
                author_id=author.id,
                content=content,
                is_internal=internal,
                created_at=when,
            )
        )

    if agent is not None:
        message(agent, RNG.choice(AGENT_REPLIES), times[1] + timedelta(minutes=10))
        if RNG.random() < 0.3:
            message(
                agent,
                RNG.choice(INTERNAL_NOTES),
                times[1] + timedelta(minutes=20),
                internal=True,
            )
    if "waiting_customer" in path:
        message(agent, RNG.choice(AGENT_QUESTIONS), times[2] + timedelta(minutes=5))
    if "resolved" in path:
        resolved_time = times[path.index("resolved")]
        message(
            agent, RNG.choice(AGENT_RESOLUTIONS), resolved_time + timedelta(minutes=2)
        )
    if final_status == "closed":
        message(customer, RNG.choice(CUSTOMER_THANKS), times[-1] - timedelta(minutes=1))
    return ticket


def main() -> None:
    parser = argparse.ArgumentParser(description="Crée des tickets de démonstration.")
    parser.add_argument(
        "--count", type=int, default=60, help="Nombre de tickets (défaut : 60)"
    )
    parser.add_argument(
        "--reset", action="store_true", help="Supprime les tickets existants avant."
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        customers = list(
            db.scalars(select(User).where(User.role == Role.CLIENT.value)).all()
        )
        agents = list(
            db.scalars(select(User).where(User.role == Role.AGENT.value)).all()
        )
        if not customers or not agents:
            print("Aucun client ou agent : lance d'abord  python -m app.db.seed")
            return

        if args.reset:
            reset_tickets(db)
        elif db.scalar(select(func.count()).select_from(Ticket)):
            print("Des tickets existent déjà. Relance avec --reset pour les recréer.")
            return

        for _ in range(args.count):
            build_ticket(db, customers, agents)
        db.commit()

        rows = db.execute(
            select(Ticket.status, func.count())
            .group_by(Ticket.status)
            .order_by(Ticket.status)
        ).all()

    print(f"\n{args.count} tickets de démonstration créés (FICTIFS). Répartition :")
    for status, count in rows:
        print(f"  - {status:17} {count}")


if __name__ == "__main__":
    main()
