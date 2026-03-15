from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class PaymentInitRequest(BaseModel):
    amount: float
    currency: str = "INR"
    plan_id: str


@router.post("/initiate")
async def initiate_payment(payload: PaymentInitRequest):
    """Initiate payment - integrate Razorpay/Stripe later."""
    return {
        "payment_id": "demo-payment-id",
        "amount": payload.amount,
        "currency": payload.currency,
        "plan_id": payload.plan_id,
        "status": "pending",
    }
