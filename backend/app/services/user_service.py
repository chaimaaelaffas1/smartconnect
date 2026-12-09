"""Règles métier liées aux utilisateurs."""

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import Role
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.security import hash_password, verify_password, password_hash_needs_update
from app.models import User
from app.schemas.user import UserAdminUpdate, UserUpdateMe
from app.services.pagination import Pagination, paginate

from app.core.security_log import security_log
from app.services import session_service


def normalize_email(email: str) -> str:
    """Les e-mails sont stockés en minuscules pour éviter les doublons (Sara@x.com / sara@x.com)."""
    return email.strip().lower()


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def get_user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("Utilisateur introuvable.")
    return user


def create_user(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str,
    phone: str | None,
    role: Role,
) -> User:
    if get_by_email(db, email) is not None:
        raise ConflictError("Un compte existe déjà avec cet e-mail.")

    user = User(
        email=normalize_email(email),
        hashed_password=hash_password(password),
        full_name=full_name.strip(),
        phone=phone,
        role=role.value,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Cas rare : deux inscriptions simultanées avec le même e-mail
        db.rollback()
        raise ConflictError("Un compte existe déjà avec cet e-mail.")
    db.refresh(user)
    return user


# Empreinte factice : sert à dépenser le même temps de calcul quand l'e-mail n'existe pas
_dummy_hash: str | None = None


def _get_dummy_hash() -> str:
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password("mot-de-passe-factice-pour-le-temps-constant")
    return _dummy_hash


def authenticate(db: Session, email: str, password: str) -> User | None:
    """Retourne l'utilisateur si e-mail et mot de passe sont corrects, sinon None."""
    user = get_by_email(db, email)
    if user is None:
        # Même durée de calcul que pour un vrai compte : l'attaquant ne peut pas « chronométrer »
        # la réponse pour savoir si l'e-mail existe (énumération de comptes).
        verify_password(password, _get_dummy_hash())
        return None
    if not verify_password(password, user.hashed_password):
        return None
    # Mise à jour transparente du coût du hachage (le mot de passe est connu à cet instant)
    if password_hash_needs_update(user.hashed_password):
        user.hashed_password = hash_password(password)
        db.commit()
    return user


def update_profile(db: Session, user: User, data: UserUpdateMe) -> User:
    # exclude_unset=True : on ne modifie QUE les champs réellement envoyés
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


def change_password(
    db: Session, user: User, current_password: str, new_password: str
) -> None:
    if not verify_password(current_password, user.hashed_password):
        security_log("password_change_refused", level="warning", user_id=user.id)
        raise BusinessRuleError("Le mot de passe actuel est incorrect.")
    if current_password == new_password:
        raise BusinessRuleError(
            "Le nouveau mot de passe doit être différent de l'ancien."
        )
    user.hashed_password = hash_password(new_password)
    db.commit()
    # Toutes les sessions (jetons de rafraîchissement ET d'accès) sont coupées : un éventuel intrus est expulsé
    session_service.revoke_all_sessions(db, user)
    security_log("password_changed", user_id=user.id)


def list_users(
    db: Session,
    pagination: Pagination,
    *,
    role: Role | None = None,
    is_active: bool | None = None,
    q: str | None = None,
) -> tuple[list[User], int]:
    stmt = select(User)
    if role is not None:
        stmt = stmt.where(User.role == role.value)
    if is_active is not None:
        stmt = stmt.where(User.is_active == is_active)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.email.ilike(pattern), User.full_name.ilike(pattern)))
    return paginate(
        db, stmt, pagination, order_by=[User.created_at.desc(), User.id.desc()]
    )


def admin_update_user(
    db: Session, user: User, data: UserAdminUpdate, acting_admin: User
) -> User:
    changes = data.model_dump(exclude_unset=True)

    # Garde-fou : un admin ne peut pas se couper l'accès à lui-même
    if user.id == acting_admin.id:
        if changes.get("is_active") is False:
            raise BusinessRuleError(
                "Vous ne pouvez pas désactiver votre propre compte."
            )
        if "role" in changes and changes["role"] != Role.ADMIN:
            raise BusinessRuleError(
                "Vous ne pouvez pas retirer votre propre rôle administrateur."
            )

    for field, value in changes.items():
        # "role" est une énumération : on stocke sa valeur texte
        setattr(user, field, value.value if isinstance(value, Role) else value)
    db.commit()

    # Traçabilité (qui a changé quoi) et effet immédiat d'une désactivation
    security_log(
        "user_updated_by_admin", level="warning", admin_id=acting_admin.id, user_id=user.id,
        changed=",".join(sorted(changes)),
    )
    if changes.get("is_active") is False:
        session_service.revoke_all_sessions(db, user)  # le compte désactivé perd ses sessions tout de suite

    db.refresh(user)
    return user

