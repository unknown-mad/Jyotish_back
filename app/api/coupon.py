from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Coupon
from ..schemas.coupon import CouponCreate, CouponResponse

router = APIRouter()


@router.get("/", response_model=List[CouponResponse])
async def list_coupons(db: Session = Depends(get_db)):
    return db.query(Coupon).filter(Coupon.is_active == True).all()


@router.post("/", response_model=CouponResponse)
async def create_coupon(payload: CouponCreate, db: Session = Depends(get_db)):
    coupon = Coupon(
        code=payload.code.upper(),
        coupon_type=payload.coupon_type,
        value=payload.value,
        min_amount=payload.min_amount,
        description=payload.description,
    )
    db.add(coupon)
    db.commit()
    db.refresh(coupon)
    return coupon


@router.post("/seed")
async def seed_default_coupons(db: Session = Depends(get_db)):
    """Seed default coupons if table is empty."""
    if db.query(Coupon).first():
        return {"message": "Coupons already exist"}
    defaults = [
        {"code": "WELCOME10", "coupon_type": "percent", "value": 10, "min_amount": 100, "description": "10% cashback"},
        {"code": "ADD500", "coupon_type": "flat", "value": 50, "min_amount": 500, "description": "₹50 cashback"},
        {"code": "TOPUP20", "coupon_type": "percent", "value": 20, "min_amount": 1000, "description": "20% cashback"},
        {"code": "SAVE100", "coupon_type": "flat", "value": 100, "min_amount": 2000, "description": "₹100 cashback"},
        {"code": "MAX25", "coupon_type": "percent", "value": 25, "min_amount": 2000, "description": "25% cashback"},
    ]
    for d in defaults:
        db.add(Coupon(**d))
    db.commit()
    return {"message": f"Seeded {len(defaults)} coupons"}
