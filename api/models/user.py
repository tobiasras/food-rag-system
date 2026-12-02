from pydantic import BaseModel


class User(BaseModel):
    id: str
    email: str


class UserCreate(BaseModel):
    email: str
    password: str


class UserUpdate(BaseModel):
    email: str | None = None
    password: str | None = None
