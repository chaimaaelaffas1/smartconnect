"""Règles métier : forfaits, abonnements, consommation et factures."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.constants import InvoiceStatus, Role, SubscriptionStatus
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.utils import add_months, first_day_of_month, utcnow
from app.models import Invoice, Plan, Subscription, UsageRecord, User
from app.schemas.plan import PlanCreate, PlanUpdate
from app.schemas.subscription import SubscriptionCreate, SubscriptionUpdate
from app.schemas.usage import UsageHistoryItem, UsageSummary
from app.services.pagination import Pagination, paginate


# =============================================================================
# FORFAITS
# =============================================================================
def list_plans(db: Session, include_inactive: bool = False) -> list[Plan]:
    stmt = select(Plan).order_by(Plan.monthly_price_mad, Plan.id)
    if not include_inactive:
        stmt = stmt.where(Plan.is_active.is_(True))
    return list(db.scalars(stmt).all())


def get_plan_or_404(db: Session, plan_id: int) -> Plan:
    plan = db.get(Plan, plan_id)
    if plan is None:
        raise NotFoundError("Forfait introuvable.")
    return plan


def _plan_name_taken(db: Session, name: str, exclude_id: int | None = None) -> bool:
    stmt = select(Plan.id).where(Plan.name == name)
    if exclude_id is not None:
        stmt = stmt.where(Plan.id != exclude_id)
    return db.scalar(stmt) is not None


def create_plan(db: Session, data: PlanCreate) -> Plan:
    if _plan_name_taken(db, data.name):
        raise ConflictError("Un forfait porte déjà ce nom.")
    plan = Plan(**data.model_dump())
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


def update_plan(db: Session, plan: Plan, data: PlanUpdate) -> Plan:
    changes = data.model_dump(exclude_unset=True)
    if (
        "name" in changes
        and changes["name"]
        and _plan_name_taken(db, changes["name"], plan.id)
    ):
        raise ConflictError("Un forfait porte déjà ce nom.")
    for field, value in changes.items():
        # Une valeur null n'a de sens que pour la description (les autres colonnes sont obligatoires)
        if value is None and field != "description":
            continue
        setattr(plan, field, value)
    db.commit()
    db.refresh(plan)
    return plan


# =============================================================================
# ABONNEMENTS
# =============================================================================
def list_subscriptions(db: Session, user_id: int | None = None) -> list[Subscription]:
    stmt = (
        select(Subscription)
        .options(joinedload(Subscription.plan))
        .order_by(Subscription.id)
    )
    if user_id is not None:
        stmt = stmt.where(Subscription.user_id == user_id)
    return list(db.scalars(stmt).all())


def get_subscription_or_404(db: Session, subscription_id: int) -> Subscription:
    subscription = db.scalar(
        select(Subscription)
        .options(joinedload(Subscription.plan))
        .where(Subscription.id == subscription_id)
    )
    if subscription is None:
        raise NotFoundError("Abonnement introuvable.")
    return subscription


def create_subscription(db: Session, data: SubscriptionCreate) -> Subscription:
    customer = db.get(User, data.user_id)
    if customer is None or customer.role != Role.CLIENT.value:
        raise NotFoundError("Client introuvable.")
    plan = get_plan_or_404(db, data.plan_id)
    if not plan.is_active:
        raise BusinessRuleError("Ce forfait n'est plus commercialisé.")

    phone_number = data.phone_number.replace(" ", "")  # on stocke sans espaces
    if db.scalar(
        select(Subscription.id).where(Subscription.phone_number == phone_number)
    ):
        raise ConflictError("Ce numéro est déjà associé à un abonnement.")

    subscription = Subscription(
        user_id=customer.id,
        plan_id=plan.id,
        phone_number=phone_number,
        status=SubscriptionStatus.ACTIVE.value,
        start_date=data.start_date or date.today(),
    )
    db.add(subscription)
    db.commit()
    return get_subscription_or_404(db, subscription.id)


def update_subscription(
    db: Session, subscription: Subscription, data: SubscriptionUpdate
) -> Subscription:
    if subscription.status == SubscriptionStatus.TERMINATED.value:
        raise ConflictError("Un abonnement résilié ne peut plus être modifié.")

    changes = data.model_dump(exclude_unset=True)
    if changes.get("plan_id") is not None:
        new_plan = get_plan_or_404(db, changes["plan_id"])
        if not new_plan.is_active:
            raise BusinessRuleError("Ce forfait n'est plus commercialisé.")
        subscription.plan_id = new_plan.id

    if changes.get("status") is not None:
        subscription.status = changes["status"].value
        if (
            changes["status"] == SubscriptionStatus.TERMINATED
            and not subscription.end_date
        ):
            subscription.end_date = date.today()

    if "end_date" in changes and changes["end_date"] is not None:
        subscription.end_date = changes["end_date"]

    db.commit()
    return get_subscription_or_404(db, subscription.id)


# =============================================================================
# CONSOMMATION (SIMULÉE)
# =============================================================================
def get_current_usage(db: Session, user: User) -> list[UsageSummary]:
    """Consommation du mois courant de chaque ligne non résiliée du client."""
    month = first_day_of_month(date.today())
    subscriptions = list(
        db.scalars(
            select(Subscription)
            .options(joinedload(Subscription.plan))
            .where(
                Subscription.user_id == user.id,
                Subscription.status != SubscriptionStatus.TERMINATED.value,
            )
            .order_by(Subscription.id)
        ).all()
    )
    if not subscriptions:
        return []

    records = db.scalars(
        select(UsageRecord).where(
            UsageRecord.subscription_id.in_([s.id for s in subscriptions]),
            UsageRecord.period_month == month,
        )
    ).all()
    by_subscription = {record.subscription_id: record for record in records}

    summaries = []
    for subscription in subscriptions:
        record = by_subscription.get(subscription.id)  # peut être absent : on affiche 0
        plan = subscription.plan
        summaries.append(
            UsageSummary(
                subscription_id=subscription.id,
                phone_number=subscription.phone_number,
                plan_name=plan.name,
                period_month=month,
                data_used_gb=record.data_used_gb if record else 0,
                data_included_gb=plan.data_gb,
                voice_used_minutes=record.voice_used_minutes if record else 0,
                voice_included_minutes=plan.voice_minutes,
                sms_used=record.sms_used if record else 0,
                sms_included=plan.sms_count,
                is_simulated=record.is_simulated if record else True,
            )
        )
    return summaries


def get_usage_history(db: Session, user: User, months: int) -> list[UsageHistoryItem]:
    """Historique des `months` derniers mois (mois courant inclus), du plus ancien au plus récent."""
    start = add_months(first_day_of_month(date.today()), -(months - 1))
    records = db.scalars(
        select(UsageRecord)
        .join(Subscription)
        .options(joinedload(UsageRecord.subscription))
        .where(Subscription.user_id == user.id, UsageRecord.period_month >= start)
        .order_by(UsageRecord.period_month, UsageRecord.subscription_id)
    ).all()
    return [
        UsageHistoryItem(
            subscription_id=record.subscription_id,
            phone_number=record.subscription.phone_number,
            period_month=record.period_month,
            data_used_gb=record.data_used_gb,
            voice_used_minutes=record.voice_used_minutes,
            sms_used=record.sms_used,
            is_simulated=record.is_simulated,
        )
        for record in records
    ]


# =============================================================================
# FACTURES (SIMULÉES)
# =============================================================================
def list_user_invoices(
    db: Session, user: User, pagination: Pagination, status: InvoiceStatus | None = None
) -> tuple[list[Invoice], int]:
    stmt = select(Invoice).join(Subscription).where(Subscription.user_id == user.id)
    if status is not None:
        stmt = stmt.where(Invoice.status == status.value)
    return paginate(
        db,
        stmt,
        pagination,
        order_by=[Invoice.period_month.desc(), Invoice.id.desc()],
        options=[joinedload(Invoice.subscription)],
    )


def get_invoice_for_user(db: Session, invoice_id: int, user: User) -> Invoice:
    """
    Un client ne voit que SES factures. Pour une facture d'un autre client, on répond
    404 (et non 403) : on ne révèle même pas qu'elle existe.
    """
    invoice = db.scalar(
        select(Invoice)
        .options(joinedload(Invoice.subscription))
        .where(Invoice.id == invoice_id)
    )
    if invoice is None:
        raise NotFoundError("Facture introuvable.")
    if user.role != Role.ADMIN.value and invoice.subscription.user_id != user.id:
        raise NotFoundError("Facture introuvable.")
    return invoice


def set_invoice_status(
    db: Session, invoice: Invoice, new_status: InvoiceStatus
) -> Invoice:
    """Simulation de paiement : AUCUN paiement réel, on change seulement le statut."""
    if invoice.status == InvoiceStatus.PAID.value:
        raise ConflictError("Cette facture est déjà payée.")
    if new_status == InvoiceStatus.PENDING:
        raise BusinessRuleError("Une facture ne peut pas être remise « en attente ».")
    if new_status.value == invoice.status:
        raise BusinessRuleError("La facture a déjà ce statut.")

    invoice.status = new_status.value
    if new_status == InvoiceStatus.PAID:
        invoice.paid_at = utcnow()
    db.commit()
    db.refresh(invoice)
    return invoice
