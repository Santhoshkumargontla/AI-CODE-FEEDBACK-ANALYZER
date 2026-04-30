from fastapi import HTTPException, status
from database import get_users_collection
from models.user import UserDocument
from auth.utils import hash_password, verify_password, create_jwt


async def register_user(email: str, password: str) -> str:
    """
    Register a new user. Returns a JWT on success.
    Raises HTTP 409 if email already exists.
    """
    users = get_users_collection()

    # Check for duplicate email
    existing = await users.find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # Hash password and create user document
    user = UserDocument(
        email=email,
        password_hash=hash_password(password),
    )
    result = await users.insert_one(user.to_mongo())
    user_id = str(result.inserted_id)

    return create_jwt(user_id)


async def login_user(email: str, password: str) -> str:
    """
    Authenticate a user. Returns a JWT on success.
    Raises HTTP 401 for invalid credentials.
    """
    users = get_users_collection()

    user_doc = await users.find_one({"email": email})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not verify_password(password, user_doc["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    user_id = str(user_doc["_id"])
    return create_jwt(user_id)
