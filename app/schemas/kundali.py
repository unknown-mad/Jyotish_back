from pydantic import BaseModel
from typing import List, Optional, Any


class KundaliRequest(BaseModel):
    name: str
    date_of_birth: str
    time_of_birth: str
    place_of_birth: str
    user_id: Optional[int] = None  # link to dashboard user


class PlanetOut(BaseModel):
    name: str
    sign: str
    house: int

    class Config:
        from_attributes = True


class KundaliResponse(BaseModel):
    user: str
    kundali: dict

    class Config:
        from_attributes = True
