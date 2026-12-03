# Operations Runbook

## 1. Purpose

This runbook explains how to start, stop, monitor, and troubleshoot the Customer Support Ticket Triage Agent.

The application uses Docker Compose, FastAPI, PostgreSQL with pgvector, Ollama, and n8n.

## 2. Prerequisites

Before starting the application, verify that:

- Docker Desktop is running.
- Docker Compose is available.
- The project environment file exists.
- The required Ollama models are available.
- n8n is running if escalation automation is required.

Never commit the actual .env file or share its secrets.

## 3. Start the Application

Navigate to the project directory:

    cd ~/customer-support-triage

Start the application and database:

    docker compose up -d --build

Check service status:

    docker compose ps

Both the app and db services should report healthy status.

## 4. Verify Application Health

Check the FastAPI health endpoint:

    curl -i http://localhost:8000/health

Expected response:

    {"status":"healthy","database":"connected"}

Open the dashboard in a browser:

    http://localhost:8000/dashboard/

Sign in using an authorized demo account.

## 5. Stop the Application

Stop running services without deleting database data:

    docker compose stop

To start the existing services again:

    docker compose start

Do not use the -v option with docker compose down because it can delete persistent database volumes.

## 6. Restart Services

Restart the application:

    docker compose restart app

Restart the database only when necessary:

    docker compose restart db

Verify service health afterward:

    docker compose ps

    curl -i http://localhost:8000/health

## 7. Monitor Application Logs

View recent application logs:

    docker compose logs --tail=100 app

Follow application logs continuously:

    docker compose logs -f app

View database logs:

    docker compose logs --tail=100 db

Use Ctrl+C to stop following logs. This does not stop the containers.

## 8. Troubleshooting

### Application is not responding

Check service status:

    docker compose ps

Inspect application logs:

    docker compose logs --tail=100 app

Restart the application if necessary:

    docker compose restart app

### Database connection failure

Check database status:

    docker compose ps db

Inspect database logs:

    docker compose logs --tail=100 db

Verify the application health endpoint after recovery.

### Ollama connection failure

Verify that Ollama is running on the host:

    ollama list

Check that the configured chat and embedding models are available.

The Docker application connects to host Ollama through host.docker.internal:11434.

### n8n escalation failure

Verify that n8n is running and accessible.

Open the n8n interface:

    http://localhost:5678

Check that the escalation workflow is active and that its webhook and callback configuration are correct.

Do not expose or share webhook secrets.

### Dashboard login failure

Verify that the application is healthy.

Check application logs for authentication errors.

Confirm that the account is active and has the appropriate role.

Never share account passwords or session tokens when troubleshooting.

## 9. Data Protection

PostgreSQL data is stored in the persistent Docker volume:

    triage_postgres_data

Avoid destructive volume operations.

Do not delete the database volume when restarting or rebuilding the application.

Do not commit .env files, credentials, customer data, or database dumps to Git.

## 10. Operational Limitations

This project is a proof of concept.

- Actual Outlook email notification is not implemented.
- Refund approval does not execute a real financial transaction.
- The application is intended for local demonstration and testing.
- Additional security, monitoring, backup, and deployment controls are required before production use.

## 11. Quick Operational Checklist

Before a demonstration:

- Confirm Docker Desktop is running.
- Confirm app and db containers are healthy.
- Verify the FastAPI health endpoint.
- Confirm Ollama and required models are available.
- Confirm n8n is available if demonstrating escalation.
- Open the dashboard and verify login.
- Confirm the required demo tickets and knowledge base data are available.

After a demonstration:

- Log out of the dashboard.
- Stop services if they are no longer needed.
- Preserve the persistent database volume.
