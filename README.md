# Atoma Beautician Booking API

This is a small FastAPI backend built for the Cuatro Labs backend assignment.

The app supports three roles:
- `user`
- `beautician`
- `admin`

It covers signup/login, beautician profile and availability management, booking creation, booking status updates, admin booking filters, and optional Redis locking for safer slot booking.

## Stack

- Python
- FastAPI
- SQLAlchemy ORM
- Pydantic
- SQLite
- JWT auth
- Redis for optional booking locks

## Project structure

The project uses a simple `router -> service -> dao` flow.

```txt
app/
  core/
  dao/
  models/
  routers/
  schemas/
  services/
  utils/
  main.py
tests/
  test_api_scenarios.py
```

What each layer does:
- `routers` handle request and response flow
- `services` keep the business logic
- `dao` handles database queries
- `models` contain SQLAlchemy ORM models
- `schemas` contain Pydantic request and response models

## Features

- JWT auth for user, beautician, and admin
- Beautician profile setup with location and services
- Beautician availability slots
- User booking creation
- Nearest available beautician selection
- Booking lifecycle:
  `requested`, `accepted`, `in_progress`, `completed`, `cancelled`
- Admin booking list with filters
- Double-booking prevention
- Optional Redis-based slot lock
- Async database setup and async API handlers

## How to run

Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the app:

```bash
uvicorn app.main:application --reload
```

Open Swagger:

```txt
http://127.0.0.1:8000/docs
```

Health check:

```txt
GET /health
```

## Environment variables

The app works without extra setup, but these environment variables are supported:

```bash
export DATABASE_URL=sqlite+aiosqlite:///./atoma_booking.db
export JWT_SECRET_KEY=super-secret-key
export JWT_ALGORITHM=HS256
export ACCESS_TOKEN_EXPIRE_MINUTES=60
export REDIS_URL=redis://localhost:6379/0
export BOOKING_LOCK_TTL_SECONDS=30
```

Notes:
- SQLite is the default database
- Redis is optional
- if Redis is not configured, the app still works with DB-level booking checks

## Main flow

### 1. Create an account

`POST /auth/signup`

```json
{
  "full_name": "Riya Sharma",
  "email_address": "riya@example.com",
  "password": "secret123",
  "role": "user"
}
```

Use `beautician` or `admin` in `role` when needed.

### 2. Login

`POST /auth/login`

```json
{
  "email_address": "riya@example.com",
  "password": "secret123"
}
```

Use the returned bearer token in Swagger.

### 3. Beautician saves profile

`POST /beauticians/profile`

```json
{
  "bio": "Certified home beauty professional",
  "city_name": "Mumbai",
  "current_latitude": 19.076,
  "current_longitude": 72.8777,
  "offered_services": ["bridal makeup", "facial"]
}
```

### 4. Beautician adds a slot

`POST /beauticians/availability`

```json
{
  "slot_start_time": "2026-04-08T10:00:00",
  "slot_end_time": "2026-04-08T11:00:00"
}
```

### 5. User creates a booking

`POST /bookings`

```json
{
  "requested_service_name": "facial",
  "requested_start_time": "2026-04-08T10:00:00",
  "requested_end_time": "2026-04-08T11:00:00",
  "customer_latitude": 19.082,
  "customer_longitude": 72.881
}
```

The app looks for:
- a beautician who offers the service
- a matching open slot
- the nearest available beautician by location

## Booking rules

- a user can create and cancel their own booking
- a beautician can accept, start, complete, or cancel their assigned booking
- invalid status changes are blocked
- admin can view bookings with filters
- overlapping beautician slots are blocked
- the same slot cannot be booked twice

## Admin filters

`GET /admin/bookings`

Supported query params:
- `status`
- `customer_user_id`
- `beautician_profile_id`

## Running tests

Run all tests:

```bash
rm -f atoma_booking.db
python3 -m unittest tests.test_api_scenarios -v
```

Run tests with Redis enabled:

```bash
export REDIS_URL=redis://127.0.0.1:6380/0
python3 -m unittest tests.test_api_scenarios -v
```

Important:
- with SQLite, run tests sequentially
- do not run the same test suite in parallel against the same database file

## Redis support

Redis is optional and used only as a short booking lock.

If `REDIS_URL` is available, the app tries to lock a slot before finishing a booking request.

If Redis is down or not configured:
- the app does not crash
- it falls back to the database flow

## Current status

The app has already been tested for:
- signup and login
- beautician profile save
- availability creation
- booking creation
- duplicate booking rejection
- invalid transition rejection
- admin access control
- cancelled slot reuse

## Requirements

The assignment asked for:
- FastAPI backend
- clean architecture
- JWT auth
- ORM
- Pydantic models
- booking flow
- concurrency handling

This project covers those requirements with a simple structure and without unnecessary files.
