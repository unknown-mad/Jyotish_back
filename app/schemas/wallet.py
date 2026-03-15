from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class AddBalanceRequest(BaseModel):
    user_id: int
    amount: float
    coupon_code: Optional[str] = None


class WalletResponse(BaseModel):
    id: int
    user_id: int
    balance: float
    used_coupons: list

    class Config:
        from_attributes = True


class TransactionResponse(BaseModel):
    id: int
    amount: float
    type: str
    coupon_code: Optional[str]
    cashback: float
    created_at: datetime

    class Config:
        from_attributes = True
