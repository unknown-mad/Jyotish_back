from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, Wallet, WalletTransaction, Coupon
from ..schemas.wallet import AddBalanceRequest, WalletResponse, TransactionResponse

router = APIRouter()

def _get_cashback(db: Session, amount: float, coupon_code: str):
    code = (coupon_code or "").strip().upper()
    if not code:
        return 0.0, False
    c = db.query(Coupon).filter(Coupon.code == code, Coupon.is_active == True).first()
    if not c or amount < c.min_amount:
        return 0.0, False
    if c.coupon_type == "percent":
        return round(amount * c.value / 100, 2), True
    return float(c.value), True


def _get_or_create_wallet(db: Session, user_id: int) -> Wallet:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if not wallet:
        wallet = Wallet(user_id=user_id, balance=0.0, used_coupons=[])
        db.add(wallet)
        db.commit()
        db.refresh(wallet)
    return wallet


@router.get("/{user_id}", response_model=WalletResponse)
async def get_wallet(user_id: int, db: Session = Depends(get_db)):
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if not wallet:
        wallet = _get_or_create_wallet(db, user_id)
    return wallet


@router.post("/add", response_model=WalletResponse)
async def add_balance(payload: AddBalanceRequest, db: Session = Depends(get_db)):
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    wallet = _get_or_create_wallet(db, payload.user_id)
    cashback = 0.0
    coupon_code = None
    used = list(wallet.used_coupons or [])

    if payload.coupon_code:
        cb, valid = _get_cashback(db, payload.amount, payload.coupon_code)
        if valid and payload.coupon_code.upper() not in used:
            cashback = cb
            coupon_code = payload.coupon_code.upper()
            used.append(coupon_code)
            wallet.used_coupons = used

    total = payload.amount + cashback
    wallet.balance = (wallet.balance or 0) + total
    tx = WalletTransaction(
        wallet_id=wallet.id,
        amount=payload.amount,
        type="credit",
        coupon_code=coupon_code,
        cashback=cashback,
    )
    db.add(tx)
    db.commit()
    db.refresh(wallet)
    return wallet


@router.get("/{user_id}/transactions")
async def list_transactions(user_id: int, db: Session = Depends(get_db)):
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if not wallet:
        return []
    txs = db.query(WalletTransaction).filter(WalletTransaction.wallet_id == wallet.id).order_by(WalletTransaction.created_at.desc()).limit(50).all()
    return txs
