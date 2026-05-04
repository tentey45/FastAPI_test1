from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette import status

from database import SessionLocal
from models import Users

router = APIRouter(prefix="/auth", tags=["auth"])

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


@router.get("/login-page")
async def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"request": request},
    )


@router.get("/login")
async def login_alias():
    # Browsers often issue GET /auth/login when users type URL directly.
    return RedirectResponse(url="/auth/login-page", status_code=status.HTTP_302_FOUND)


@router.post("/login")
async def login(
    request: Request,
    db: db_dependency,
    username: str = Form(...),
    password: str = Form(...),
):
    user = db.query(Users).filter(Users.username == username).first()
    if user is None or user.password != password:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"request": request, "error": "Invalid username or password"},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return {"message": "Login successful", "username": user.username, "email": user.email}


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    db: db_dependency,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
):
    existing = db.query(Users).filter(Users.username == username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    user = Users(username=username, email=email, password=password)
    db.add(user)
    db.commit()
    return {"message": "User created", "username": username}