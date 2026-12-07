from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User
from app.domain.auth.schemas import UpdateProfileRequest, UserResponse
from app.infrastructure.database.session import get_db

router = APIRouter(tags=["profile"])


@router.get("/me", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_profile(
    payload: UpdateProfileRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    current_user.display_name = (
        payload.display_name.strip() if payload.display_name else None
    )
    db.commit()
    db.refresh(current_user)
    return current_user
