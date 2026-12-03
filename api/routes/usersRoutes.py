from fastapi import APIRouter, HTTPException
from psycopg.errors import UniqueViolation

from models.user import User, UserCreate, UserUpdate
from repository.UserRepo import create, fetch, update

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", status_code=201)
async def create_user(body: UserCreate) -> User:
    try:
        return await create(body.email, body.password)
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="email already registered")


@router.get("/{user_id}")
async def get_user(user_id: str) -> User:
    user = await fetch(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="user not found")
    return user


@router.patch("/{user_id}")
async def update_user(user_id: str, body: UserUpdate) -> User:
    try:
        user = await update(user_id, email=body.email, password=body.password)
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="email already registered")
    if user is None:
        raise HTTPException(status_code=404, detail="user not found")
    return user
