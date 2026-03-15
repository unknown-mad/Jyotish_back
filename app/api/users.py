from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas.user import UserCreate, UserUpdate, UserResponse

router = APIRouter()


@router.get("/", response_model=List[UserResponse])
async def list_users(db: Session = Depends(get_db)):
    """List all users."""
    return db.query(User).order_by(User.id.desc()).all()


@router.post("/", response_model=UserResponse)
async def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    """Create dashboard user (profile with birth details)."""
    user = User(
        name=payload.name,
        email=payload.email,
        mobile=payload.mobile,
        date_of_birth=payload.date_of_birth,
        birth_time=payload.birth_time,
        birth_place=payload.birth_place,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/me")
async def get_current_user():
    """Placeholder - replace with auth."""
    return {
        "id": 1,
        "name": "Demo User",
        "email": "demo@example.com",
        "plan": "free",
    }


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return user
