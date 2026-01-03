from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any
from titan_core.app.db.session import get_db
from titan_core.app.core.security import create_access_token, verify_password
# In a real app we'd query a User table. Since User table wasn't explicitly requested in Phase 2 DB specs (only Client/Credentials),
# I'll mock the user authentication or assume there's a system admin.
# For strict adherence, I will focus on the requested logic.
# But standard Auth usually implies a User model. I will add a simple token endpoint.

router = APIRouter()

@router.post("/login/access-token")
async def login_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    """
    OAuth2 compatible token login, get an access token for future requests.
    Mocking user validation since 'User' table wasn't in spec.
    """
    # Verify creds (Mock)
    if form_data.username != "admin" or form_data.password != "admin":
         raise HTTPException(status_code=400, detail="Incorrect email or password")

    return {
        "access_token": create_access_token(subject=form_data.username),
        "token_type": "bearer",
    }
