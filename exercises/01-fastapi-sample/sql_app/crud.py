import logging
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from . import auth, models, schemas

LOGGER = logging.getLogger("sql_app.crud")


def get_user(db: Session, user_id: int) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()


def get_user_by_token_hash(db: Session, token_hash: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.api_token_hash == token_hash).first()


def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[models.User]:
    return db.query(models.User).offset(skip).limit(limit).all()


def create_user(db: Session, user: schemas.UserCreate) -> Tuple[models.User, str]:
    fake_hashed_password = user.password + "notreallyhashed"
    db_user = models.User(email=user.email, hashed_password=fake_hashed_password)
    plain_token = auth.generate_token()
    db_user.api_token_hash = auth.token_hash(plain_token)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    LOGGER.info(
        "User created with API token",
        extra={
            "event": "user.created",
            "user_id": db_user.id,
        },
    )
    return db_user, plain_token


def get_items(db: Session, skip: int = 0, limit: int = 100) -> List[models.Item]:
    return db.query(models.Item).offset(skip).limit(limit).all()


def get_items_by_owner(db: Session, owner_id: int) -> List[models.Item]:
    return db.query(models.Item).filter(models.Item.owner_id == owner_id).all()


def create_user_item(db: Session, item: schemas.ItemCreate, user_id: int) -> models.Item:
    db_item = models.Item(**item.dict(), owner_id=user_id)
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    LOGGER.info(
        "Item created",
        extra={"event": "item.created", "item_id": db_item.id, "owner_id": user_id},
    )
    return db_item


def deactivate_user_and_transfer_items(db: Session, target_user_id: int) -> models.User:
    target_user = get_user(db, target_user_id)
    if not target_user:
        raise ValueError("user not found")

    candidate = (
        db.query(models.User)
        .filter(models.User.is_active == True, models.User.id != target_user_id)
        .order_by(models.User.id.asc())
        .first()
    )

    if not candidate:
        raise RuntimeError("no active user available")

    LOGGER.info(
        "Transferring items from user",
        extra={
            "event": "user.deactivate_transfer",
            "target_user_id": target_user_id,
            "destination_user_id": candidate.id,
        },
    )

    db.query(models.Item).filter(models.Item.owner_id == target_user_id).update(
        {"owner_id": candidate.id}, synchronize_session=False
    )

    target_user.is_active = False
    db.add(target_user)
    db.commit()
    db.refresh(target_user)

    return candidate
