# RegistrarQueue

RegistrarQueue is a web-based queue management system for the Registrar's Office at MSU-IIT. It lets students join the queue for a registrar service (such as a transcript request, enrollment certification, or ID validation) from their phone or laptop, check their ticket number and position in line, and lets registrar staff call, serve, or mark tickets as no-show from a dashboard. It is built with Flask, Jinja and Bootstrap for CCC181, and currently keeps its data in memory (a Python list), so tickets reset whenever the app restarts. The staff dashboard (/staff) is open to everyone for now. Staff login comes in a later week.

## How to run

1. Create and activate a virtual environment:

   ```
   python -m venv .venv
   # Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
   ```

2. Install the packages:

   ```
   pip install -r requirements.txt
   ```

3. Start the app:

   ```
   flask --app app run --debug
   ```

4. Open http://127.0.0.1:5000 in your browser.

## Project Requirements

The functional and non-functional requirements,
MVP scope, and requirements validation are documented
in [RegistrarQueue Requirements](docs/requirements.md).

## Running RegistrarQueue

### Prerequisites

- Python 3.11 or newer
- Docker Desktop
- Git

### Installation

Clone the repository:

```bash
git clone https://github.com/slyoh26/CCC181.git
cd CCC181
```

Create and activate a virtual environment (Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the environment configuration:

```powershell
Copy-Item .env.example .env
```

Configure POSTGRES_PASSWORD and DATABASE_URL in .env.
Ensure both use the same database password.

Start PostgreSQL:

```bash
docker compose up -d
docker compose ps
```

Wait until PostgreSQL is healthy.

Apply migrations and seed the registrar services:

```bash
flask --app app db upgrade
flask --app app seed
```

Run the application:

```bash
flask --app app run --debug
```

Open http://127.0.0.1:5000.

### Stopping the Application

Stop Flask using Ctrl+C, then run:

```bash
docker compose down
```

Do not use docker compose down -v unless intentionally
resetting the database.

### Current Limitations

Staff authentication and authorization are deferred to Week 11.
Staff routes are currently accessible without authentication.
This application is intended for local development and
testing using fictional requester information.

### Documentation

- [Requirements](docs/requirements.md)
- [Database Schema](docs/week4/schema.md)
- [Schema Review](docs/week4/schema-review.md)
- [Validation](docs/week4/validation.md)
- [Persistence Testing](docs/week4/persistence.md)
- [Week 4 Report](docs/week4/report.md)

## REST API

[API documentation](docs/api.md)
