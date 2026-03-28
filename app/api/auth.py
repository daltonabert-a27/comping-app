from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from passlib.context import CryptContext

from app.db.crud import get_db
from app.db.models import User
from app.schemas.auth import UserCreate, UserLogin, UserResponse
from app.dependencies import get_current_user

router = APIRouter()

# FIX: bcrypt_sha256 avoids bcrypt's 72-byte password limit
pwd_context = CryptContext(schemes=["bcrypt_sha256"], deprecated="auto")  # [web:312]


@router.post("/register")
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter_by(username=user_data.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    hashed = pwd_context.hash(user_data.password)
    user = User(username=user_data.username, password_hash=hashed)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "User registered", "user": UserResponse.from_orm(user)}


@router.post("/login")
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(username=credentials.username).first()
    if not user or not pwd_context.verify(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # NOTE: keep your existing JWT creation code here (whatever you already had working)
    # Return {"access_token": "...", "token_type": "bearer"}
    raise HTTPException(status_code=501, detail="Paste your JWT code here")


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user
