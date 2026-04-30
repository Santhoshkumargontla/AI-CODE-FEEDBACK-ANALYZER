from fastapi import APIRouter
from auth.models import SignupRequest, LoginRequest, TokenResponse
from auth.service import register_user, login_user

router = APIRouter()


@router.post("/signup", response_model=TokenResponse, status_code=201)
async def signup(request: SignupRequest) -> TokenResponse:
    """Register a new user and return a JWT."""
    token = await register_user(request.email, request.password)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest) -> TokenResponse:
    """Authenticate a user and return a JWT."""
    token = await login_user(request.email, request.password)
    return TokenResponse(access_token=token)
