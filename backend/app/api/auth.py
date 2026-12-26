import re
import sqlite3
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from typing import Literal, Optional
from backend.app.services.auth_service import (SESSION_COOKIE, authenticate, create_session,
    create_user, get_current_user, revoke_session, set_session_cookie)

router=APIRouter(prefix="/auth",tags=["Authentication"])

class SignupInput(BaseModel):
    email: str = Field(min_length=5,max_length=254)
    display_name: str = Field(min_length=1,max_length=100)
    password: str = Field(min_length=10,max_length=200)

class LoginInput(BaseModel):
    email: str
    password: str
    portal: Optional[Literal["user","doctor","admin"]]=None

@router.post("/signup")
def signup(payload: SignupInput, response: Response):
    email=payload.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):
        raise HTTPException(status_code=400,detail="Enter a valid email address.")
    try:
        user=create_user(email,payload.display_name,payload.password,"user")
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409,detail="An account with this email already exists.")
    set_session_cookie(response,create_session(user["id"]))
    return {"user":user}

@router.post("/login")
def login(payload: LoginInput,response: Response):
    user=authenticate(payload.email,payload.password)
    if not user: raise HTTPException(status_code=401,detail="Email or password is incorrect.")
    if payload.portal and user["role"]!=payload.portal:
        raise HTTPException(status_code=403,detail="This account does not have access to the selected portal.")
    set_session_cookie(response,create_session(user["id"]))
    return {"user":user}

@router.post("/logout")
def logout(request: Request,response: Response):
    token=request.cookies.get(SESSION_COOKIE)
    if token: revoke_session(token)
    response.delete_cookie(SESSION_COOKIE,path="/",httponly=True,samesite="lax")
    return {"status":"signed_out"}

@router.get("/me")
def me(user=Depends(get_current_user)):
    return {"user":user}
