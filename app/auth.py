from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from .database import SessionLocal
from . import crud

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def current_user(request: Request, db: Session) -> dict:
    username = request.cookies.get("username", "guest")
    u = crud.get_user_by_username(db, username) if username != "guest" else None
    return {"username": u.username if u else "guest", "role": u.role if u else "guest"}

@router.get("/login", response_class=HTMLResponse, tags=["UI"])
def login_form(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("login.html", {"request": request, "user": current_user(request, db)})

@router.post("/login", response_class=RedirectResponse, tags=["UI"])
def login(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    # навчальний логін: пароль = логін (тільки для лаби)
    if not username or password != username:
        return RedirectResponse("/login", status_code=303)

    user = crud.get_user_by_username(db, username)
    if not user:
        role = "admin" if username.lower() == "admin" else "user"
        user = crud.create_user(db, username=username, hashed_password=password, role=role)

    resp = RedirectResponse(url="/passes", status_code=303)
    resp.set_cookie("username", username, httponly=True)
    return resp

@router.get("/logout", response_class=RedirectResponse, tags=["UI"])
def logout():
    resp = RedirectResponse(url="/login", status_code=303)
    resp.delete_cookie("username")
    return resp
