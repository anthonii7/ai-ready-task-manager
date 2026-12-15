from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.database import get_db
from app.exceptions import DuplicateError
from app.models import User
from app.schemas.user import TokenResponse, UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    summary="Create an account",
    responses={409: {"description": "Username or email already registered"}},
)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user.

    - **username**: 3-50 characters, must be unique
    - **email**: 5-200 characters, must be unique
    - **password**: at least 8 characters (stored as a bcrypt hash, never returned)
    """
    if db.query(User).filter(User.username == user.username).first():
        raise DuplicateError(f"Username '{user.username}' is already registered")
    if db.query(User).filter(User.email == user.email).first():
        raise DuplicateError(f"Email '{user.email}' is already registered")

    db_user = User(username=user.username, email=user.email, hashed_password=hash_password(user.password))
    try:
        db.add(db_user)
        db.commit()
    except IntegrityError:  # backup in case two sign-ups happen at the same time
        db.rollback()
        raise DuplicateError("Username or email is already registered")
    db.refresh(db_user)
    return db_user


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Log in and get a token",
    responses={401: {"description": "Wrong username or password"}},
)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Log in with **form fields** (not JSON).

    - **username** and **password**
    - Returns an `access_token` to use as `Authorization: Bearer <token>`
    - The token expires after the time set in `.env`
    """
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"access_token": create_access_token(user.username), "token_type": "bearer"}


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get my profile",
    responses={401: {"description": "Not logged in or token expired"}},
)
def read_me(current_user: User = Depends(get_current_user)):
    """
    Return the logged-in user's profile.

    - Needs a valid token
    """
    return current_user
