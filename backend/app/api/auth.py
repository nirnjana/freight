import os
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
import uuid
import logging

from app.db.database import get_db
from app.db.models import User

logger = logging.getLogger(__name__)

SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-freightsentinel-hackathon-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str

class OTPRequest(BaseModel):
    email: EmailStr
    password: str

class OTPVerify(BaseModel):
    email: EmailStr
    otp: str

# In-memory mock for OTPs (Normally Redis)
MOCK_OTP_STORE = {}

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
    if user is None:
        raise credentials_exception
    return user

def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

# Auto-seed mock user if necessary for ease of Dev Testing
def get_or_create_dev_user(db: Session, email: str, password: str):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        logger.info(f"Auto-provisioning missing DEV user: {email}")
        user = User(email=email, full_name="Development User", role="admin")
        user.set_password(password)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user

@router.post("/login", response_model=Token)
def simple_login(req: OTPRequest, db: Session = Depends(get_db)):
    """Standard JSON login exactly matching DEPLOYMENT_GUIDE.md"""
    user = get_or_create_dev_user(db, req.email, req.password)
    
    if not user.verify_password(req.password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
        
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "refresh_token": "mock-refresh", "token_type": "bearer"}

@router.post("/token")
def swagger_login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """OAuth2 compatible token login for Swagger UI"""
    user = get_or_create_dev_user(db, form_data.username, form_data.password)
    
    if not user.verify_password(form_data.password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
        
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/login/otp-request")
def request_otp(req: OTPRequest, db: Session = Depends(get_db)):
    # Authenticate user first
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not user.verify_password(req.password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    
    # Generate 6-digit mock OTP
    otp = "123456" # Hardcoded for hackathon prototype testing
    MOCK_OTP_STORE[req.email] = otp
    
    # MOCK EMAIL SENDING
    logger.info(f"MOCK MFA: Sending OTP {otp} to {req.email}")
    
    return {"msg": "OTP sent to email. Please verify."}

@router.post("/login/otp-verify", response_model=Token)
def verify_otp(req: OTPVerify, db: Session = Depends(get_db)):
    if MOCK_OTP_STORE.get(req.email) != req.otp:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
        
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status_code=400, detail="User not found")
        
    # Clear OTP
    del MOCK_OTP_STORE[req.email]
    
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    refresh_token = create_access_token(
        data={"sub": str(user.id), "type": "refresh"},
        expires_delta=timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )
    
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}

@router.get("/google/login")
def google_login_scaffold():
    """
    Bonus: Scaffold endpoint for Google OAuth.
    Normally redirects to: https://accounts.google.com/o/oauth2/v2/auth?client_id=...
    """
    return {
        "url":f"https://accounts.google.com/o/oauth2/v2/auth?client_id=MOCK_CLIENT_ID&response_type=code&scope=openid%20email%20profile&redirect_uri=http://localhost:8000/api/v1/auth/google/callback"
    }

@router.get("/google/callback")
def google_callback_scaffold(code: str):
    """
    Validates code against Google, issues local JWT.
    """
    if code != "MOCK_CODE":
         pass # Normally exchange token here
         
    return {"access_token": "mocked_jwt_token", "token_type": "bearer"}
