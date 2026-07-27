# Smart Meeting Room Booking System

A production-quality meeting room booking web application built with **FastAPI**, **SQLite**, **Bootstrap 5**, and **APScheduler**.

---

## Features

- **5 Meeting Rooms** (4 to 15 people capacity)
- **Office Hours Enforcement**: Bookings only between 9:00 AM and 6:00 PM
- **Conflict Prevention**: Double-booking and overlap detection
- **Capacity Validation**: Attendee count vs. room capacity
- **Auto Room Release**: Rooms released automatically when meetings end (every 1 minute via APScheduler)
- **Daily Cleanup**: Active bookings cleared at 6:00 AM daily while preserving history
- **Real-time Dashboard**: Live clock, 30-second auto-refresh, toast notifications
- **Responsive UI**: Bootstrap 5, mobile-friendly

---

## Project Structure

```
app/
├── api/
│   └── routes.py           # REST API endpoints
├── core/
│   ├── config.py           # App configuration
│   └── scheduler.py        # APScheduler jobs
├── database/
│   └── database.py         # SQLAlchemy engine & session
├── models/
│   └── models.py           # ORM models (Room, Booking)
├── repositories/
│   ├── room_repository.py      # Room data access layer
│   └── booking_repository.py   # Booking data access layer
├── schemas/
│   └── schemas.py          # Pydantic request/response models
├── services/
│   └── booking_service.py  # Business logic
├── static/
│   ├── css/style.css       # Custom styles
│   └── js/app.js           # Frontend JavaScript
├── templates/
│   └── index.html          # Main dashboard template
├── utils/
│   └── helpers.py          # Utility functions
└── main.py                 # FastAPI app entry point
```

---

## Setup & Run

### 1. Clone / Navigate to the project

```bash
cd "Assignment"
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the server

```bash
uvicorn app.main:app --reload
```

### 5. Open the application

Navigate to: **http://127.0.0.1:8000**

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/rooms` | List all meeting rooms |
| `GET` | `/api/rooms/status` | Rooms with current availability |
| `GET` | `/api/available` | Available rooms for a time range |
| `GET` | `/api/bookings` | List bookings (filterable) |
| `POST` | `/api/book` | Create a new booking |
| `DELETE` | `/api/bookings/{id}` | Cancel a booking |
| `GET` | `/health` | Health check |

### Interactive API Docs

- Swagger UI: **http://127.0.0.1:8000/docs**
- ReDoc: **http://127.0.0.1:8000/redoc**

---

## Meeting Rooms

| Room | Name | Capacity |
|------|------|----------|
| Room 1 | The Focus Pod | 4 people |
| Room 2 | The Collaboration Hub | 6 people |
| Room 3 | The Strategy Room | 8 people |
| Room 4 | The Board Room | 10 people |
| Room 5 | The Auditorium | 15 people |

---

## Validation Rules

- Bookings must be within **9:00 AM – 6:00 PM**
- Start time must be before end time
- Booking date must be today or a future date
- Attendees count must not exceed room capacity
- No overlapping bookings for the same room

---

## Scheduler Jobs

| Job | Schedule | Action |
|-----|----------|--------|
| `release_ended_meetings` | Every 1 minute | Deactivates bookings whose `end_time` has passed |
| `daily_cleanup` | Daily at 6:00 AM | Deactivates all active bookings from past days |

---

## Technology Stack

- **Backend**: Python 3.10+, FastAPI, SQLAlchemy, Pydantic v2
- **Database**: SQLite (file-based, no external server required)
- **Scheduler**: APScheduler 3.x
- **Frontend**: HTML5, Bootstrap 5.3, Bootstrap Icons, Vanilla JS
- **Templating**: Jinja2
