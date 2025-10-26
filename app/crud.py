from sqlalchemy.orm import Session
from sqlalchemy import select, text
from . import models

# ---------- Users ----------
def get_user_by_username(db: Session, username: str):
    return db.execute(select(models.User).where(models.User.username == username)).scalar_one_or_none()

def create_user(db: Session, username: str, hashed_password: str, role: str):
    u = models.User(username=username, hashed_password=hashed_password, role=role)
    db.add(u); db.commit(); db.refresh(u)
    return u

# ---------- Employees ----------
def list_employees(db: Session):
    return db.execute(select(models.Employee).order_by(models.Employee.id)).scalars().all()

def create_employee(db: Session, full_name: str, position: str | None = None):
    e = models.Employee(full_name=full_name, position=position)
    db.add(e); db.commit(); db.refresh(e)
    return e

# ---------- Passes ----------
def list_passes(db: Session):
    return db.execute(select(models.Pass).order_by(models.Pass.id.desc())).scalars().all()

def get_pass(db: Session, pass_id: int):
    return db.execute(select(models.Pass).where(models.Pass.id == pass_id)).scalar_one_or_none()

def create_pass(db: Session, number: str, type_: str, status: str, employee_id: int | None):
    p = models.Pass(number=number, type=type_, status=status, employee_id=employee_id or None)
    db.add(p); db.commit(); db.refresh(p)
    return p

def update_pass(db: Session, pass_id: int, number: str, type_: str, status: str, employee_id: int | None):
    p = get_pass(db, pass_id)
    if not p: return None
    p.number, p.type, p.status, p.employee_id = number, type_, status, (employee_id or None)
    db.commit(); db.refresh(p)
    return p

def delete_pass(db: Session, pass_id: int):
    p = get_pass(db, pass_id)
    if not p: return None
    db.delete(p); db.commit()
    return p

# ---------- Logs ----------
def list_logs(db: Session):
    sql = text("""
        SELECT l.id, l.timestamp, l.action, l.note,
               p.number AS pass_number
        FROM access_logs l
        JOIN passes p ON p.id = l.pass_id
        ORDER BY l.timestamp DESC
    """)
    return [dict(row) for row in db.execute(sql).mappings().all()]

def create_log(db: Session, pass_id: int, action: str, note: str | None = None):
    log = models.AccessLog(pass_id=pass_id, action=action, note=note or "")
    db.add(log); db.commit(); db.refresh(log)
    return log
