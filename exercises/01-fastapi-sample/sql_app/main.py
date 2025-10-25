import logging
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Response, status
from sqlalchemy.orm import Session

from . import auth, crud, models, schemas
from .database import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

LOGGER = logging.getLogger("sql_app.app")


# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health-check")
def health_check():
    return {"status": "ok"}


def get_current_user(
    db: Session = Depends(get_db),
    x_api_token: Optional[str] = Header(default=None, alias=auth.HEADER_NAME),
) -> models.User:
    if not x_api_token:
        LOGGER.warning(
            "Missing API token header",
            extra={"event": "auth.missing_token"},
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="X-API-TOKEN header required")

    digest = auth.token_hash(x_api_token)
    user = crud.get_user_by_token_hash(db, digest)
    if not user or not user.is_active:
        LOGGER.warning(
            "Invalid or inactive token",
            extra={"event": "auth.invalid_token"},
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive token")

    LOGGER.debug(
        "Authenticated request",
        extra={"event": "auth.success", "user_id": user.id},
    )
    return user


@app.post("/users/", response_model=schemas.UserCreateResponse)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        LOGGER.warning(
            "Email already registered",
            extra={"event": "user.duplicate", "email": user.email},
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    db_user, token = crud.create_user(db=db, user=user)
    LOGGER.info(
        "Issued API token for user",
        extra={
            "event": "user.token_issued",
            "user_id": db_user.id,
        },
    )
    return schemas.UserCreateResponse(user=db_user, api_token=token)


@app.get("/users/", response_model=List[schemas.UserWithItems])
def read_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    users = crud.get_users(db, skip=skip, limit=limit)
    return users


@app.get("/users/{user_id}", response_model=schemas.UserWithItems)
def read_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    db_user = crud.get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return db_user


@app.post("/users/{user_id}/items/", response_model=schemas.Item)
def create_item_for_user(
    user_id: int,
    item: schemas.ItemCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    return crud.create_user_item(db=db, item=item, user_id=user_id)


@app.get("/items/", response_model=List[schemas.Item])
def read_items(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    items = crud.get_items(db, skip=skip, limit=limit)
    return items


@app.get("/me/items", response_model=List[schemas.Item])
def read_my_items(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return crud.get_items_by_owner(db, owner_id=current_user.id)


@app.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    db_user = crud.get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if current_user.id != user_id:
        LOGGER.warning(
            "Forbidden delete attempt",
            extra={"event": "user.delete_forbidden", "requester_id": current_user.id, "target_user_id": user_id},
        )
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete yourself")

    try:
        transfer_target = crud.deactivate_user_and_transfer_items(db, target_user_id=user_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    except RuntimeError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No active user to transfer items")

    LOGGER.info(
        "User deactivated",
        extra={
            "event": "user.deactivated",
            "user_id": user_id,
            "transferred_to": transfer_target.id,
        },
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
