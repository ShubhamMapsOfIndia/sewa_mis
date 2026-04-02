# SEWA MIS — Demo Application
FastAPI Backend + React Admin Frontend

## What this demo shows
- FastAPI backend with JWT authentication
- Role-based access (admin / supervisor / validator / field)
- React Admin connected to FastAPI — user management, creche management, children, attendance
- Operational dashboard with live data
- Read-only endpoint for Central MIS Dashboard integration
- Auto-generated Swagger UI at http://localhost:8000/docs

---

## Setup — Backend (FastAPI)

### Step 1 — Install Python dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 2 — Run the server
```bash
uvicorn main:app --reload --port 8000
```

Server starts at: http://localhost:8000
Swagger UI at:    http://localhost:8000/docs

### Default login credentials (auto-created on first run)
| Username  | Password   | Role       |
|-----------|------------|------------|
| admin     | Admin@123  | Admin      |
| field1    | Field@123  | Field      |
| field2    | Field@123  | Field      |
| super1    | Super@123  | Supervisor |
| valid1    | Valid@123  | Validator  |

---

## Setup — Frontend (React Admin)

### Step 1 — Install dependencies
```bash
cd frontend
npm install
```

### Step 2 — Start the app
```bash
npm start
```

Frontend starts at: http://localhost:3000

### Login
- Username: admin
- Password: Admin@123
- Only admin role can access the admin panel

---

## What you can do in the admin panel

### Dashboard
- See total creches, children, active users
- See today's attendance summary

### Users
- View all 21 users
- Create new users with role assignment
- Edit user details, change role, assign creche
- Activate / deactivate users
- Delete users

### Creches
- View all creches
- Create new creche with location and worker
- Edit creche details
- Delete creche

### Children
- View all enrolled children
- Add new child with creche assignment

### Attendance
- View all attendance records

---

## Central MIS Dashboard integration

Your SEWA Central MIS Dashboard team just needs:

1. API Base URL: http://localhost:8000 (or your production URL)
2. Swagger Docs: http://localhost:8000/docs
3. Read-only endpoint: GET /central-mis/summary

Example call:
```bash
curl http://localhost:8000/central-mis/summary
```

Returns:
```json
{
  "total_creches": 3,
  "total_children": 6,
  "present_today": 4,
  "absent_today": 1,
  "total_users": 5,
  "as_of": "2024-01-15T10:30:00"
}
```

---

## Project structure
```
sewa_mis/
├── backend/
│   ├── main.py           ← FastAPI app (all endpoints)
│   ├── requirements.txt  ← Python dependencies
│   └── sewa_mis.db       ← SQLite database (auto-created)
└── frontend/
    ├── package.json      ← Node dependencies
    ├── public/
    │   └── index.html
    └── src/
        ├── index.js      ← React entry point
        └── App.jsx       ← React Admin (all admin UI)
```

---

## API Endpoints summary

| Method | Endpoint              | Access    | Description              |
|--------|-----------------------|-----------|--------------------------|
| POST   | /token                | Public    | Login                    |
| GET    | /me                   | Any user  | Current user info        |
| GET    | /dashboard/summary    | Any user  | System overview          |
| GET    | /dashboard/attendance-today | Any | Today's attendance       |
| GET    | /users                | Admin     | List all users           |
| POST   | /users                | Admin     | Create user              |
| PUT    | /users/{id}           | Admin     | Update user              |
| DELETE | /users/{id}           | Admin     | Delete user              |
| GET    | /creches              | Any user  | List creches             |
| POST   | /creches              | Admin     | Create creche            |
| GET    | /children             | Any user  | List children            |
| POST   | /children             | Any user  | Add child                |
| GET    | /attendance           | Any user  | List attendance          |
| POST   | /attendance           | Any user  | Mark attendance          |
| GET    | /central-mis/summary  | Public    | Central MIS read-only    |
