from fastapi import APIRouter, HTTPException, Depends, Form
from fastapi.security import OAuth2PasswordRequestForm
import time
import uuid

router = APIRouter()

# Simple mock in-memory token store / validation
MOCK_TOKENS = {}
# Mock user store
MOCK_USERS = {}
# Mock OTP store
MOCK_OTPS = {}

@router.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Mock login endpoint. Accepts any username and password, 
    returns a mock token for frontend development.
    """
    if not form_data.username or not form_data.password:
        raise HTTPException(status_code=400, detail="Username and password required")
        
    token = str(uuid.uuid4())
    MOCK_TOKENS[token] = {
        "username": form_data.username,
        "expires_at": time.time() + 3600  # 1 hour
    }
    
    return {"access_token": token, "token_type": "bearer"}

@router.post("/register")
async def register(
    username: str = Form(...),
    password: str = Form(...)
):
    """
    Mock registration endpoint.
    """
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    
    # Store user (mock)
    MOCK_USERS[username] = password
    
    # Return a token immediately for seamless login after registration
    token = str(uuid.uuid4())
    MOCK_TOKENS[token] = {
        "username": username,
        "expires_at": time.time() + 3600
    }
    
    return {"access_token": token, "token_type": "bearer", "message": "User registered successfully"}

@router.post("/send_otp")
async def send_otp(phone: str = Form(...)):
    """
    Mock endpoint to send OTP.
    """
    if not phone:
        raise HTTPException(status_code=400, detail="Phone number required")
    
    # In a real app, send SMS. Here we just mock an OTP.
    # We will use "1234" as a static mock OTP for demo purposes.
    MOCK_OTPS[phone] = "1234"
    
    return {"message": "OTP sent successfully. (Mock OTP: 1234)"}

@router.post("/verify_otp")
async def verify_otp(
    phone: str = Form(...),
    otp: str = Form(...)
):
    """
    Mock endpoint to verify OTP.
    """
    if not phone or not otp:
        raise HTTPException(status_code=400, detail="Phone and OTP required")
        
    if phone not in MOCK_OTPS or MOCK_OTPS[phone] != otp:
        # Check against a master OTP "1234" just in case state cleared
        if otp != "1234":
            raise HTTPException(status_code=401, detail="Invalid OTP")
            
    token = str(uuid.uuid4())
    MOCK_TOKENS[token] = {
        "username": phone,
        "expires_at": time.time() + 3600
    }
    
    # Clear used OTP
    if phone in MOCK_OTPS:
        del MOCK_OTPS[phone]
        
    return {"access_token": token, "token_type": "bearer"}

@router.get("/me")
async def get_current_user(token: str):
    """
    Mock endpoint to get current user details from token.
    """
    if token not in MOCK_TOKENS or MOCK_TOKENS[token]["expires_at"] < time.time():
        raise HTTPException(status_code=401, detail="Invalid or expired token")
        
    return {"username": MOCK_TOKENS[token]["username"]}
