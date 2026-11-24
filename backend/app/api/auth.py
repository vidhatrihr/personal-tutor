from fastapi import APIRouter, Depends, HTTPException, status

from app.crud.user import create_user, get_user_by_email, get_user_by_username
from app.database import async_session_factory
from app.deps import get_current_user
from app.schemas.auth import Message, Token, UserCreate, UserLogin, UserOut
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate):
    async with async_session_factory() as session:
        if await get_user_by_email(session, user_in.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
            )
        if await get_user_by_username(session, user_in.username):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Username already taken"
            )
        user = await create_user(session, user_in)
        return UserOut.model_validate(user)


@router.post("/login", response_model=Token)
async def login(user_in: UserLogin):
    async with async_session_factory() as session:
        user = await get_user_by_email(session, user_in.email)
        if user is None or not verify_password(user_in.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )
        token = create_access_token(subject=user.email)
        return Token(access_token=token, token_type="bearer")


@router.post("/logout", response_model=Message)
async def logout():
    # Stateless JWT: the client discards the token. Endpoint provided for API completeness.
    return Message(detail="Logged out successfully")


@router.get("/me", response_model=UserOut)
async def me(current_user: UserOut = Depends(get_current_user)):
    return current_user
