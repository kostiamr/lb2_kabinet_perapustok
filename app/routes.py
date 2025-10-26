from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import text
from . import crud
from .database import SessionLocal, is_postgres

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def current_user(request: Request, db: Session):
    from .auth import current_user as _cu
    return _cu(request, db)

# ---------- UI: index ----------
@router.get("/", response_class=HTMLResponse, tags=["UI"])
def index(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("index.html", {"request": request, "user": current_user(request, db)})

# ---------- UI: passes ----------
@router.get("/passes", response_class=HTMLResponse, tags=["UI"])
def passes_page(request: Request, db: Session = Depends(get_db)):
    q = (request.query_params.get("q") or "").strip()
    employees = crud.list_employees(db)

    if q and is_postgres():
        rows = db.execute(text("""
            SELECT p.id, p.number, p.type, p.status, p.employee_id
            FROM passes p
            LEFT JOIN employees e ON e.id = p.employee_id
            WHERE to_tsvector('simple', coalesce(p.number,'')) @@ plainto_tsquery('simple', unaccent(:q))
               OR to_tsvector('simple', coalesce(e.full_name,'')) @@ plainto_tsquery('simple', unaccent(:q))
            ORDER BY p.id DESC
        """), {"q": q}).mappings().all()
        class P: pass
        passes = []
        for r in rows:
            p = P(); p.id=r["id"]; p.number=r["number"]; p.type=r["type"]; p.status=r["status"]; p.employee_id=r["employee_id"]
            passes.append(p)
    else:
        passes = crud.list_passes(db)

    return templates.TemplateResponse("passes.html", {
        "request": request,
        "passes": passes,
        "employees": employees,
        "user": current_user(request, db),
        "q": q
    })

@router.post("/passes/create", response_class=RedirectResponse, tags=["UI"])
def passes_create(
        number: str = Form(...),
        type: str = Form(...),
        status: str = Form(...),
        employee_id: int | None = Form(None),
        db: Session = Depends(get_db), request: Request = None
):
    if current_user(request, db)["role"] != "admin":
        return RedirectResponse("/passes", status_code=303)
    crud.create_pass(db, number, type, status, employee_id)
    return RedirectResponse("/passes", status_code=303)

@router.get("/passes/edit/{pass_id}", response_class=HTMLResponse, tags=["UI"])
def passes_edit(pass_id: int, request: Request, db: Session = Depends(get_db)):
    p = crud.get_pass(db, pass_id)
    if not p:
        return RedirectResponse("/passes", status_code=303)
    return templates.TemplateResponse("edit_pass.html", {
        "request": request,
        "pass": p,
        "employees": crud.list_employees(db),
        "user": current_user(request, db)
    })

@router.post("/passes/update/{pass_id}", response_class=RedirectResponse, tags=["UI"])
def passes_update(
        pass_id: int,
        number: str = Form(...),
        type: str = Form(...),
        status: str = Form(...),
        employee_id: int | None = Form(None),
        db: Session = Depends(get_db), request: Request = None
):
    if current_user(request, db)["role"] != "admin":
        return RedirectResponse("/passes", status_code=303)
    crud.update_pass(db, pass_id, number, type, status, employee_id)
    return RedirectResponse("/passes", status_code=303)

@router.get("/passes/delete/{pass_id}", response_class=RedirectResponse, tags=["UI"])
def passes_delete(pass_id: int, request: Request, db: Session = Depends(get_db)):
    if current_user(request, db)["role"] != "admin":
        return RedirectResponse("/passes", status_code=303)
    crud.delete_pass(db, pass_id)
    return RedirectResponse("/passes", status_code=303)

# ---------- UI: employees ----------
@router.get("/employees", response_class=HTMLResponse, tags=["UI"])
def employees_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("employees.html", {
        "request": request,
        "employees": crud.list_employees(db),
        "user": current_user(request, db)
    })

@router.post("/employees/create", response_class=RedirectResponse, tags=["UI"])
def employees_create(full_name: str = Form(...), position: str = Form(""),
                     db: Session = Depends(get_db), request: Request = None):
    if current_user(request, db)["role"] != "admin":
        return RedirectResponse("/employees", status_code=303)
    crud.create_employee(db, full_name, position)
    return RedirectResponse("/employees", status_code=303)

# ---------- UI: logs ----------
@router.get("/logs", response_class=HTMLResponse, tags=["UI"])
def logs_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("logs.html", {
        "request": request,
        "logs": crud.list_logs(db),
        "passes": crud.list_passes(db),
        "user": current_user(request, db)
    })

@router.post("/logs/create", response_class=RedirectResponse, tags=["UI"])
def logs_create(pass_id: int = Form(...), action: str = Form(...), note: str = Form(""),
                db: Session = Depends(get_db), request: Request = None):
    if current_user(request, db)["role"] != "admin":
        return RedirectResponse("/logs", status_code=303)
    crud.create_log(db, pass_id, action, note)
    return RedirectResponse("/logs", status_code=303)

# ---------- API: FTS search (ЛР#2) ----------
@router.get("/api/passes/search", tags=["API"])
def api_passes_search(q: str = "", db: Session = Depends(get_db)):
    q = (q or "").strip()
    if not q:
        return []
    if is_postgres():
        rows = db.execute(text("""
            SELECT p.id, p.number, p.type, p.status, e.full_name AS employee
            FROM passes p LEFT JOIN employees e ON e.id = p.employee_id
            WHERE to_tsvector('simple', coalesce(p.number,'')) @@ plainto_tsquery('simple', unaccent(:q))
               OR to_tsvector('simple', coalesce(e.full_name,'')) @@ plainto_tsquery('simple', unaccent(:q))
            ORDER BY p.id DESC LIMIT 50
        """), {"q": q}).mappings().all()
    else:
        like = f"%{q}%"
        rows = db.execute(text("""
            SELECT p.id, p.number, p.type, p.status, e.full_name AS employee
            FROM passes p LEFT JOIN employees e ON e.id = p.employee_id
            WHERE p.number LIKE :like OR e.full_name LIKE :like
            ORDER BY p.id DESC LIMIT 50
        """), {"like": like}).mappings().all()
    return [dict(r) for r in rows]

@router.get("/api/passes/search", tags=["API"])
def api_passes_search(q: str = "", db: Session = Depends(get_db)):
    q = (q or "").strip()
    if not q:
        return []

    if is_postgres():
        # FTS (унікальна перевага Postgres)
        sql = text("""
            SELECT p.id, p.number, p.type, p.status, e.full_name AS employee
            FROM passes p
            LEFT JOIN employees e ON e.id = p.employee_id
            WHERE
                to_tsvector('simple', coalesce(p.number,'')) @@ plainto_tsquery('simple', unaccent(:q))
             OR to_tsvector('simple', coalesce(e.full_name,'')) @@ plainto_tsquery('simple', unaccent(:q))
            ORDER BY p.id DESC
            LIMIT 50;
        """)
        rows = db.execute(sql, {"q": q}).mappings().all()
        return [dict(r) for r in rows]
    else:
        # Fallback для SQLite — простий LIKE, щоб не ламалось
        like = f"%{q}%"
        rows = db.execute(text("""
            SELECT p.id, p.number, p.type, p.status, e.full_name AS employee
            FROM passes p
            LEFT JOIN employees e ON e.id = p.employee_id
            WHERE p.number LIKE :like OR e.full_name LIKE :like
            ORDER BY p.id DESC
            LIMIT 50;
        """), {"like": like}).mappings().all()
        return [dict(r) for r in rows]