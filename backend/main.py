
from pathlib import Path
from contextlib import asynccontextmanager
import sqlite3

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


# =========================
# AccessBridge configuration
# =========================

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "accessbridge.db"
FRONTEND_DIR = BASE_DIR / "frontend"

TASKS = [
    "work_status",
    "work_documents",
    "work_cv",
    "work_advice",
    "employer_policy",
    "employer_role",
    "employer_onboarding",
    "finance_provider",
    "finance_documents",
    "finance_questions",
]


# =========================
# Database
# =========================

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                full_name TEXT DEFAULT '',
                location TEXT DEFAULT 'Kenya',
                user_type TEXT DEFAULT 'job_seeker',
                goal TEXT DEFAULT '',
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                completed INTEGER NOT NULL DEFAULT 0
            )
        """)

        db.execute(
            "INSERT OR IGNORE INTO profile (id) VALUES (1)"
        )

        for task_id in TASKS:
            db.execute(
                "INSERT OR IGNORE INTO tasks (id, completed) VALUES (?, 0)",
                (task_id,)
            )


# =========================
# Application startup
# =========================

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AccessBridge",
    description="Removing barriers. Unlocking opportunities.",
    version="1.0.0",
    lifespan=lifespan,
)


# =========================
# CORS - Netlify connection
# =========================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================
# Request models
# =========================

class ProfileInput(BaseModel):
    full_name: str = Field(default="", max_length=100)
    location: str = Field(default="Kenya", max_length=80)
    user_type: str = Field(default="job_seeker", max_length=30)
    goal: str = Field(default="", max_length=250)


class TaskInput(BaseModel):
    completed: bool


# =========================
# Homepage
# =========================

@app.get("/", response_class=HTMLResponse)
def homepage():
    page = FRONTEND_DIR / "index.html"

    if not page.exists():
        return HTMLResponse(
            "<h1>AccessBridge frontend missing</h1>",
            status_code=500
        )

    return HTMLResponse(page.read_text(encoding="utf-8"))


if FRONTEND_DIR.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=str(FRONTEND_DIR)),
        name="assets"
    )


# =========================
# Health check
# =========================

@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "service": "AccessBridge API"
    }


# =========================
# Profile endpoints
# =========================

@app.get("/api/profile")
def get_profile():
    with connect() as db:
        row = db.execute(
            "SELECT * FROM profile WHERE id=1"
        ).fetchone()

        return dict(row)


@app.post("/api/profile")
def save_profile(data: ProfileInput):

    if data.user_type not in {
        "job_seeker",
        "employer",
        "support_worker"
    }:
        raise HTTPException(
            status_code=400,
            detail="Please choose a valid account type."
        )

    with connect() as db:
        db.execute("""
            UPDATE profile
            SET full_name=?,
                location=?,
                user_type=?,
                goal=?,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=1
        """, (
            data.full_name.strip(),
            data.location.strip(),
            data.user_type,
            data.goal.strip()
        ))

    return {
        "saved": True,
        "message": "Your profile has been saved."
    }


# =========================
# Checklist endpoints
# =========================

@app.get("/api/tasks")
def get_tasks():
    with connect() as db:
        rows = db.execute(
            "SELECT id, completed FROM tasks ORDER BY id"
        ).fetchall()

        return {
            row["id"]: bool(row["completed"])
            for row in rows
        }


@app.put("/api/tasks/{task_id}")
def update_task(task_id: str, data: TaskInput):

    if task_id not in TASKS:
        raise HTTPException(
            status_code=404,
            detail="Task not found."
        )

    with connect() as db:
        db.execute(
            "UPDATE tasks SET completed=? WHERE id=?",
            (int(data.completed), task_id)
        )

    return {
        "id": task_id,
        "completed": data.completed
    }


# =========================
# Readiness Navigator
# =========================

def any_task(task_id):
    with connect() as db:
        row = db.execute(
            "SELECT completed FROM tasks WHERE id=?",
            (task_id,)
        ).fetchone()

        return bool(row["completed"]) if row else False


@app.get("/api/roadmap")
def roadmap():

    with connect() as db:
        rows = db.execute(
            "SELECT completed FROM tasks"
        ).fetchall()

        profile = db.execute(
            "SELECT user_type, goal FROM profile WHERE id=1"
        ).fetchone()

    total = len(rows)
    done = sum(int(row["completed"]) for row in rows)
    score = round(done / total * 100) if total else 0

    next_steps = []

    if not any_task("work_status"):
        next_steps.append(
            "Clarify your current documentation and work-authorisation "
            "questions with the Department of Refugee Services or a "
            "qualified legal support provider."
        )

    if not any_task("work_documents"):
        next_steps.append(
            "Make a private checklist of the documents you already have. "
            "Do not upload identity documents to this demo."
        )

    if not any_task("employer_policy"):
        next_steps.append(
            "If you are hiring, confirm role-specific requirements "
            "with the relevant Kenyan authorities before making a decision."
        )

    if not any_task("finance_provider"):
        next_steps.append(
            "Ask a regulated financial institution directly which "
            "identification documents it accepts and what alternatives "
            "may apply."
        )

    if not next_steps:
        next_steps.append(
            "Review your checklist periodically and confirm any legal, "
            "employer or financial requirements with the relevant institution."
        )

    return {
        "score": score,
        "completed": done,
        "total": total,
        "next_steps": next_steps,
        "goal": profile["goal"] if profile else ""
    }


# =========================
# Official resources
# =========================

@app.get("/api/resources")
def resources():

    return [
        {
            "title": "Department of Refugee Services (DRS)",
            "type": "Government guidance",
            "description": (
                "Official information on refugee and asylum-seeker "
                "services, documentation and support."
            ),
            "url": "https://www.refugee.go.ke/"
        },
        {
            "title": "DRS documentation information",
            "type": "Documentation",
            "description": (
                "Overview of documentation recognised by the "
                "Department of Refugee Services."
            ),
            "url": "https://refugee.go.ke/documentation"
        },
        {
            "title": "Directorate of Immigration – Class M",
            "type": "Work and permits",
            "description": (
                "Official information about the Class M permit for "
                "recognised refugees and eligible spouses. "
                "Confirm current requirements directly."
            ),
            "url": "https://immigration.go.ke/class-m-refugees/"
        },
        {
            "title": "eFNS Class M information pack",
            "type": "Application information",
            "description": (
                "Official online information pack for Class M "
                "applications and requirements."
            ),
            "url": "https://fns.immigration.go.ke/infopack/permits/classM/"
        },
        {
            "title": "Refugees Act, 2021",
            "type": "Law and policy",
            "description": (
                "Read the Kenyan Refugees Act. This platform does not "
                "interpret the law or determine individual eligibility."
            ),
            "url": "https://refugee.go.ke/sites/default/files/downloads/Refugees-Act-2021.pdf"
        },
        {
            "title": "UNHCR Kenya – Livelihoods and economic inclusion",
            "type": "Support and livelihoods",
            "description": (
                "Information about livelihoods, work permits and "
                "economic inclusion support in Kenya."
            ),
            "url": "https://help.unhcr.org/kenya/kakuma/livelihoods/"
        }
    ]
git add backend/main.py