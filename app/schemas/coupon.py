from pydantic import BaseModel
from typing import Optional


class CouponCreate(BaseModel):
    code: str
    coupon_type: str  # "percent" or "flat"
    value: float
    min_amount: float = 0
    description: Optional[str] = None


class CouponResponse(BaseModel):
    id: int
    code: str
    coupon_type: str
    value: float
    min_amount: float
    description: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True
