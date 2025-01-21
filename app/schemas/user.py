from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional

class UserBase(BaseModel):
    email: EmailStr
    username: str
    
    model_config = ConfigDict(from_attributes=True)
    
class UserCreate(UserBase):
    password: str
    
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = None
    password: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)
    
class UserInDB(UserBase):
    id: str
    is_active: bool = True
    hashed_password: str
    
    model_config = ConfigDict(from_attributes=True)
    
class User(BaseModel):
    id: str
    email: EmailStr
    username: str
    is_active: bool = True
    
    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    
class TokenData(BaseModel):
    user_id: Optional[str] = None
