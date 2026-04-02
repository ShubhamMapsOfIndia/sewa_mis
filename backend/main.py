from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
import bcrypt
from jose import JWTError, jwt
from datetime import datetime, timedelta
from pydantic import BaseModel
from typing import Optional, List
import os

# ── Config ────────────────────────────────────────────────────────────────────
SECRET_KEY   = "sewa-mis-secret-key-change-in-production"
ALGORITHM    = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480  # 8 hours

DATABASE_URL = "sqlite:///./sewa_mis.db"

# ── Database setup ─────────────────────────────────────────────────────────────
engine       = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base         = declarative_base()

# ── Models ────────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"
    id         = Column(Integer, primary_key=True, index=True)
    username   = Column(String, unique=True, index=True)
    full_name  = Column(String)
    email      = Column(String, unique=True, index=True)
    role       = Column(String)   # admin / supervisor / validator / field
    creche     = Column(String, nullable=True)
    is_active  = Column(Boolean, default=True)
    hashed_password = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

class Creche(Base):
    __tablename__ = "creches"
    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String)
    location   = Column(String)
    worker_name = Column(String)
    is_active  = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    children   = relationship("Child", back_populates="creche_rel")

class Child(Base):
    __tablename__ = "children"
    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String)
    age         = Column(Integer)
    gender      = Column(String)
    creche_id   = Column(Integer, ForeignKey("creches.id"))
    is_active   = Column(Boolean, default=True)
    enrolled_on = Column(DateTime, default=datetime.utcnow)
    creche_rel  = relationship("Creche", back_populates="children")

class Attendance(Base):
    __tablename__ = "attendance"
    id         = Column(Integer, primary_key=True, index=True)
    child_id   = Column(Integer, ForeignKey("children.id"))
    creche_id  = Column(Integer, ForeignKey("creches.id"))
    date       = Column(String)
    present    = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Stock(Base):
    __tablename__ = "stock"
    id         = Column(Integer, primary_key=True, index=True)
    creche_id  = Column(Integer, ForeignKey("creches.id"))
    item_name  = Column(String)
    quantity   = Column(Float)
    type       = Column(String)   # inflow / outflow
    date       = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

# ── Pydantic Schemas ───────────────────────────────────────────────────────────
class UserCreate(BaseModel):
    username  : str
    full_name : str
    email     : str
    role      : str
    creche    : Optional[str] = None
    password  : str

class UserOut(BaseModel):
    id        : int
    username  : str
    full_name : str
    email     : str
    role      : str
    creche    : Optional[str]
    is_active : bool
    created_at: datetime
    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    full_name : Optional[str] = None
    email     : Optional[str] = None
    role      : Optional[str] = None
    creche    : Optional[str] = None
    is_active : Optional[bool] = None

class CrecheCreate(BaseModel):
    name        : str
    location    : str
    worker_name : str

class CrecheOut(BaseModel):
    id          : int
    name        : str
    location    : str
    worker_name : str
    is_active   : bool
    created_at  : datetime
    class Config:
        from_attributes = True

class ChildCreate(BaseModel):
    name      : str
    age       : int
    gender    : str
    creche_id : int

class ChildOut(BaseModel):
    id        : int
    name      : str
    age       : int
    gender    : str
    creche_id : int
    is_active : bool
    class Config:
        from_attributes = True

class AttendanceCreate(BaseModel):
    child_id  : int
    creche_id : int
    date      : str
    present   : bool

class AttendanceOut(BaseModel):
    id        : int
    child_id  : int
    creche_id : int
    date      : str
    present   : bool
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token : str
    token_type   : str
    role         : str
    full_name    : str

class DashboardSummary(BaseModel):
    total_creches   : int
    total_children  : int
    total_users     : int
    active_children : int

# ── Auth helpers ───────────────────────────────────────────────────────────────
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))

def create_token(data: dict):
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload  = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    return user

def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="SEWA MIS API",
    description="Digital MIS for Creche-Based Nutrition & Childcare Project",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Seed database ──────────────────────────────────────────────────────────────
def seed_data(db: Session):
    if db.query(User).first():
        return  # already seeded

    # Default admin
    admin = User(
        username="admin", full_name="System Administrator",
        email="admin@sewa.org", role="admin",
        hashed_password=hash_password("Admin@123"), is_active=True
    )
    db.add(admin)

    # Sample users
    users = [
        User(username="field1",  full_name="Priya Sharma",   email="priya@sewa.org",
             role="field",      creche="Creche 1", hashed_password=hash_password("Field@123")),
        User(username="field2",  full_name="Anita Patel",    email="anita@sewa.org",
             role="field",      creche="Creche 2", hashed_password=hash_password("Field@123")),
        User(username="super1",  full_name="Meena Verma",    email="meena@sewa.org",
             role="supervisor", hashed_password=hash_password("Super@123")),
        User(username="valid1",  full_name="Sunita Gupta",   email="sunita@sewa.org",
             role="validator",  hashed_password=hash_password("Valid@123")),
    ]
    for u in users:
        db.add(u)

    # Sample creches
    creches = [
        Creche(name="Creche 1", location="Sector 4, Ahmedabad",  worker_name="Priya Sharma"),
        Creche(name="Creche 2", location="Sector 7, Ahmedabad",  worker_name="Anita Patel"),
        Creche(name="Creche 3", location="Sector 12, Ahmedabad", worker_name="Kavita Singh"),
    ]
    for c in creches:
        db.add(c)
    db.flush()

    # Sample children
    children_data = [
        ("Ravi Kumar", 3, "Male",   creches[0].id),
        ("Sita Devi",  4, "Female", creches[0].id),
        ("Mohan Lal",  2, "Male",   creches[0].id),
        ("Gita Bai",   3, "Female", creches[1].id),
        ("Ramesh",     4, "Male",   creches[1].id),
        ("Lakshmi",    2, "Female", creches[2].id),
    ]
    for name, age, gender, cid in children_data:
        db.add(Child(name=name, age=age, gender=gender, creche_id=cid))

    db.commit()
    print("✅ Database seeded with sample data")
    print("👤 Admin login: username=admin  password=Admin@123")

# ── Startup ────────────────────────────────────────────────────────────────────
@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_data(db)
    db.close()

# ── Auth endpoints ─────────────────────────────────────────────────────────────
@app.post("/token", response_model=Token, tags=["Auth"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="User account is inactive")
    token = create_token({"sub": user.username, "role": user.role})
    return {"access_token": token, "token_type": "bearer",
            "role": user.role, "full_name": user.full_name}

@app.get("/me", tags=["Auth"])
def get_me(current_user: User = Depends(get_current_user)):
    return {"id": current_user.id, "username": current_user.username,
            "full_name": current_user.full_name, "role": current_user.role,
            "email": current_user.email, "creche": current_user.creche}

# ── Dashboard ──────────────────────────────────────────────────────────────────
@app.get("/dashboard/summary", response_model=DashboardSummary, tags=["Dashboard"])
def dashboard_summary(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return DashboardSummary(
        total_creches   = db.query(Creche).filter(Creche.is_active == True).count(),
        total_children  = db.query(Child).count(),
        active_children = db.query(Child).filter(Child.is_active == True).count(),
        total_users     = db.query(User).filter(User.is_active == True).count(),
    )

@app.get("/dashboard/attendance-today", tags=["Dashboard"])
def attendance_today(db: Session = Depends(get_db), _=Depends(get_current_user)):
    today = datetime.utcnow().strftime("%Y-%m-%d")
    records   = db.query(Attendance).filter(Attendance.date == today).all()
    present   = sum(1 for r in records if r.present)
    absent    = sum(1 for r in records if not r.present)
    return {"date": today, "present": present, "absent": absent, "total": present + absent}

# ── Users (Admin only) ─────────────────────────────────────────────────────────
@app.get("/users", response_model=List[UserOut], tags=["Users"])
def list_users(db: Session = Depends(get_db), _=Depends(require_admin)):
    return db.query(User).all()

@app.post("/users", response_model=UserOut, tags=["Users"])
def create_user(user: UserCreate, db: Session = Depends(get_db), _=Depends(require_admin)):
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    db_user = User(
        username=user.username, full_name=user.full_name,
        email=user.email, role=user.role, creche=user.creche,
        hashed_password=hash_password(user.password)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.get("/users/{user_id}", response_model=UserOut, tags=["Users"])
def get_user(user_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@app.put("/users/{user_id}", response_model=UserOut, tags=["Users"])
def update_user(user_id: int, update: UserUpdate,
                db: Session = Depends(get_db), _=Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    for field, value in update.dict(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user

@app.delete("/users/{user_id}", tags=["Users"])
def delete_user(user_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()
    return {"message": "User deleted"}

# ── Creches ────────────────────────────────────────────────────────────────────
@app.get("/creches", response_model=List[CrecheOut], tags=["Creches"])
def list_creches(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Creche).all()

@app.post("/creches", response_model=CrecheOut, tags=["Creches"])
def create_creche(creche: CrecheCreate, db: Session = Depends(get_db), _=Depends(require_admin)):
    db_creche = Creche(**creche.dict())
    db.add(db_creche)
    db.commit()
    db.refresh(db_creche)
    return db_creche

@app.put("/creches/{creche_id}", response_model=CrecheOut, tags=["Creches"])
def update_creche(creche_id: int, creche: CrecheCreate,
                  db: Session = Depends(get_db), _=Depends(require_admin)):
    db_creche = db.query(Creche).filter(Creche.id == creche_id).first()
    if not db_creche:
        raise HTTPException(status_code=404, detail="Creche not found")
    for field, value in creche.dict().items():
        setattr(db_creche, field, value)
    db.commit()
    db.refresh(db_creche)
    return db_creche

@app.delete("/creches/{creche_id}", tags=["Creches"])
def delete_creche(creche_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    db_creche = db.query(Creche).filter(Creche.id == creche_id).first()
    if not db_creche:
        raise HTTPException(status_code=404, detail="Creche not found")
    db.delete(db_creche)
    db.commit()
    return {"message": "Creche deleted"}

# ── Children ───────────────────────────────────────────────────────────────────
@app.get("/children", response_model=List[ChildOut], tags=["Children"])
def list_children(creche_id: Optional[int] = None,
                  db: Session = Depends(get_db), _=Depends(get_current_user)):
    q = db.query(Child)
    if creche_id:
        q = q.filter(Child.creche_id == creche_id)
    return q.all()

@app.post("/children", response_model=ChildOut, tags=["Children"])
def create_child(child: ChildCreate, db: Session = Depends(get_db),
                 _=Depends(get_current_user)):
    db_child = Child(**child.dict())
    db.add(db_child)
    db.commit()
    db.refresh(db_child)
    return db_child

# ── Attendance ─────────────────────────────────────────────────────────────────
@app.get("/attendance", response_model=List[AttendanceOut], tags=["Attendance"])
def list_attendance(date: Optional[str] = None, creche_id: Optional[int] = None,
                    db: Session = Depends(get_db), _=Depends(get_current_user)):
    q = db.query(Attendance)
    if date:
        q = q.filter(Attendance.date == date)
    if creche_id:
        q = q.filter(Attendance.creche_id == creche_id)
    return q.all()

@app.post("/attendance", response_model=AttendanceOut, tags=["Attendance"])
def mark_attendance(att: AttendanceCreate, db: Session = Depends(get_db),
                    _=Depends(get_current_user)):
    # Check if already marked
    existing = db.query(Attendance).filter(
        Attendance.child_id == att.child_id,
        Attendance.date == att.date
    ).first()
    if existing:
        existing.present = att.present
        db.commit()
        db.refresh(existing)
        return existing
    db_att = Attendance(**att.dict())
    db.add(db_att)
    db.commit()
    db.refresh(db_att)
    return db_att

# ── Read-only summary for Central MIS Dashboard ────────────────────────────────
@app.get("/central-mis/summary", tags=["Central MIS (Read-only)"])
def central_mis_summary(db: Session = Depends(get_db)):
    """
    Read-only endpoint for SEWA Central MIS Dashboard.
    No auth required for demo — add read-only token in production.
    """
    today = datetime.utcnow().strftime("%Y-%m-%d")
    att_today = db.query(Attendance).filter(Attendance.date == today).all()
    return {
        "total_creches"    : db.query(Creche).filter(Creche.is_active==True).count(),
        "total_children"   : db.query(Child).filter(Child.is_active==True).count(),
        "present_today"    : sum(1 for a in att_today if a.present),
        "absent_today"     : sum(1 for a in att_today if not a.present),
        "total_users"      : db.query(User).filter(User.is_active==True).count(),
        "as_of"            : datetime.utcnow().isoformat(),
    }
