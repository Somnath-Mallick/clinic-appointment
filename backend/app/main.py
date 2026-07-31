from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine
from .api.user import router as user_router
from .models.user import User
from .models.doctor import Doctor
from .models.patient import Patient
from .models.appointment import Appointment
from .api.doctor import router as doctor_router
from .api.patient import router as patient_router
from .api.appointment import router as appointment_router

# Create database tables
Base.metadata.create_all(bind=engine)

def seed_default_user():
    from .database import SessionLocal
    from .models.user import User
    from .api.user import hash_password
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.username == "admin").first():
            admin_user = User(
                username="admin",
                email="admin@clinic.com",
                hashed_password=hash_password("admin123"),
                is_admin=True
            )
            db.add(admin_user)
            db.commit()
    except Exception as e:
        db.rollback()
        print(f"Seed error: {e}")
    finally:
        db.close()

seed_default_user()

app = FastAPI(title="Niyati Python Fullstack Template")

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get('/health')
def health():
    return {'ok': True, 'service': 'api', 'stack': 'python'}

@app.get('/api/version')
def version():
    return {'version': 'starter-v1', 'runtime': 'python', 'deploy_target': 'render'}

@app.get('/api/ping')
def ping():
    return {'ok': True, 'message': 'pong'}

@app.get("/")
def root():
    return {"message": "PostgreSQL Connected Successfully"}

# Include User API router
app.include_router(user_router, prefix="/api/users", tags=["users"])

# Include Doctor, Patient, and Appointment API routers
app.include_router(doctor_router, prefix="/api/doctors", tags=["doctors"])
app.include_router(patient_router, prefix="/api/patients", tags=["patients"])
app.include_router(appointment_router, prefix="/api/appointments", tags=["appointments"])


