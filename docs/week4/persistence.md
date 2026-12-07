# Week 4 — Persistence Testing

## Objective

Verify that RegistrarQueue retains its data after restarting
Flask and PostgreSQL, satisfying NFR-01.

## Before Restart

Test tickets were created across multiple registrar services.
Staff actions were performed to demonstrate different ticket
statuses, including waiting, called, served and left.

### Staff Dashboard

![Dashboard before restart](screenshots/11-dashboard-before.png)

### Database Records

![Database before restart](screenshots/11-database-before.png)

## Restart Procedure

1. Stopped the Flask application using Ctrl+C.
2. Ran docker compose down.
3. Verified that no containers were running.
4. Ran docker compose up -d.
5. Waited until PostgreSQL became healthy.
6. Restarted the Flask application.

The PostgreSQL named volume was preserved throughout the test.

## After Restart

### Staff Dashboard

![Dashboard after restart](screenshots/11-dashboard-after.png)

### Database Records

![Database after restart](screenshots/11-database-after.png)

## Persistence Result

The ticket IDs, statuses, service IDs and creation timestamps
remained unchanged after restarting Docker and Flask.

NFR-01: PASS.

## Rebuild from Scratch

After recording the persistence evidence, the database was
rebuilt using the following commands:

```bash
docker compose down -v
docker compose up -d
flask --app app db upgrade
flask --app app seed
flask --app app run --debug
```

The migrations successfully recreated the database schema.
The seed command restored the registrar services.
The application opened successfully and a new ticket was
created through the join form.

Rebuild test: PASS.

## Conclusion

RegistrarQueue successfully demonstrated persistent storage
and database reconstruction using PostgreSQL, Docker,
SQLAlchemy and Flask-Migrate.