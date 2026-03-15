from pydantic import BaseModel
from typing import Optional


class UserCreate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    mobile: Optional[str] = None
    date_of_birth: Optional[str] = None
    birth_time: Optional[str] = None
    birth_place: Optional[str] = None


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    mobile: Optional[str] = None
    date_of_birth: Optional[str] = None
    birth_time: Optional[str] = None
    birth_place: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    name: Optional[str]
    email: Optional[str]
    mobile: Optional[str]
    date_of_birth: Optional[str]
    birth_time: Optional[str]
    birth_place: Optional[str]

    class Config:
        from_attributes = True
