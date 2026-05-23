from pydantic import BaseModel, Field
from typing import Optional


# ── Auth ──
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1)


class LoginResponse(BaseModel):
    token: str
    username: str
    role: str


# ── User ──
class UserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    role: str = Field(default="user", pattern="^(admin|user)$")
    email: str = Field(default="", max_length=100)


class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=2, max_length=50)
    password: Optional[str] = Field(None, min_length=6, max_length=100)
    role: Optional[str] = Field(None, pattern="^(admin|user)$")
    email: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = None


# ── Product ──
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    category: str = Field(default="", max_length=50)
    price: float = Field(..., gt=0, description="价格必须大于 0")
    stock: int = Field(default=0, ge=0, description="库存不能为负数")
    status: str = Field(default="on", pattern="^(on|off)$")
    description: str = Field(default="", max_length=500)


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    category: Optional[str] = Field(None, max_length=50)
    price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    status: Optional[str] = Field(None, pattern="^(on|off)$")
    description: Optional[str] = Field(None, max_length=500)
