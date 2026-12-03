# Customer Support Ticket Triage Agent

An AI-powered customer support ticket triage system that classifies incoming tickets, retrieves relevant knowledge base information, verifies customer and order context, and routes sensitive actions through human approval.

The application combines a local large language model (LLM), retrieval-augmented generation (RAG), PostgreSQL, FastAPI, and n8n automation.

## 1. Project Overview

Customer support teams receive requests involving delivery issues, refunds, returns, cancellations, product information, and other service-related questions.

Handling these requests manually can be time-consuming and inconsistent.

This project demonstrates an AI-assisted workflow that:

1. Classifies incoming support tickets.
2. Identifies intent, urgency, and customer sentiment.
3. Retrieves relevant knowledge base articles.
4. Verifies customer and order information.
5. Generates responses grounded in retrieved information.
6. Applies permission checks to sensitive operations.
7. Requests human approval before restricted actions.
8. Escalates high-priority tickets through n8n.

The system is designed as a human-in-the-loop support assistant. It does not independently execute sensitive business actions.

## 2. Key Features

- **AI ticket classification:** Structured classification of intent, urgency, sentiment, and reasoning.
- **Knowledge base retrieval:** Retrieves relevant support articles using vector similarity search.
- **Grounded responses:** Generates answers using retrieved knowledge and citations, with an abstention response when sufficient evidence is unavailable.
- **Customer and order verification:** Retrieves customer and order context from PostgreSQL.
- **Role-based access control:** Separates support-agent and support-lead permissions.
- **Human approval:** Restricts sensitive operations, including high-value refunds, until an authorized lead approves them.
- **Audit logging:** Records important approval and escalation events.
- **n8n integration:** Sends high-priority escalation events to an n8n workflow.
- **Web dashboard:** Provides a browser interface for authentication, ticket processing, and approval workflows.
- **Automated tests:** Includes unit and integration-oriented tests for core functionality.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Backend API | FastAPI |
| Programming language | Python 3.14 |
| LLM runtime | Ollama |
| Chat model | qwen3.5:2b |
| Embedding model | nomic-embed-text |
| Database | PostgreSQL 17 |
| Vector search | pgvector |
| Validation | Pydantic |
| Automation | n8n |
| Frontend | HTML, CSS, JavaScript |
| Testing | pytest |
| Code quality | Ruff |
| Dependency management | uv |
| Containerization | Docker and Docker Compose |

## 4. Architecture

The main request flow is:

1. A support agent logs into the dashboard.
2. The agent selects a customer support ticket.
3. The application classifies the ticket using the local LLM.
4. The RAG component retrieves relevant knowledge base sections.
5. Customer and order tools retrieve verified information from PostgreSQL.
6. The application generates a response using the available evidence.
7. Sensitive actions are submitted for human approval.
8. High-priority tickets can trigger an n8n escalation workflow.
9. Important actions are recorded for auditing.

### Main components

- `app/classifier.py` — ticket classification.
- `app/rag.py` — knowledge base retrieval.
- `app/answer.py` — grounded response generation.
- `app/agent.py` — agent workflow orchestration.
- `app/order_tools.py` — customer and order information.
- `app/refund_tools.py` — refund eligibility and related operations.
- `app/approval.py` — approval workflow and authorization.
- `app/auth.py` — authentication and user sessions.
- `app/main.py` — FastAPI routes and application integration.

## 5. Project Structure

```text
customer-support-triage/
├── app/
│   ├── agent.py
│   ├── answer.py
│   ├── approval.py
│   ├── auth.py
│   ├── classifier.py
│   ├── main.py
│   ├── order_tools.py
│   ├── rag.py
│   └── refund_tools.py
├── database/
│   └── schema.sql
├── data/
│   └── articles/
├── docs/
│   ├── acceptance-criteria.md
│   ├── ai-use-log.md
│   ├── assumptions.md
│   ├── data-privacy.md
│   └── requirements.md
├── evaluations/
│   ├── golden_set.jsonl
│   └── results/
├── frontend/
│   ├── app.js
│   ├── index.html
│   └── style.css
├── scripts/
│   ├── classify_tickets.py
│   ├── evaluate_golden_set.py
│   ├── seed_articles.py
│   ├── seed_core.py
│   ├── seed_tickets.py
│   └── set_user_password.py
├── tests/
├── Dockerfile
├── compose.yaml
├── pyproject.toml
├── uv.lock
└── README.md
```

## 6. Prerequisites

Install the following before running the application:

- Python 3.14
- uv
- Docker Desktop with Docker Compose
- Ollama
- Git

Pull the required Ollama models:

```bash
ollama pull qwen3.5:2b
ollama pull nomic-embed-text:latest
```

Ensure Ollama is running and the models are available before processing tickets or generating knowledge base embeddings.

## 7. Configuration

Create a local environment file from the example:

```bash
cp .env.example .env
```

Before starting the application, configure the required values in `.env`.

Important settings include:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `OLLAMA_HOST` | Ollama server address |
| `LLM_MODEL` | Chat model |
| `EMBEDDING_MODEL` | Embedding model |
| `REFUND_APPROVAL_LIMIT` | Threshold for additional refund approval |
| `TOP_K` | Number of knowledge base results |
| `SIMILARITY_THRESHOLD` | Retrieval similarity threshold |
| `SECRET_KEY` | Application secret |
| `N8N_WEBHOOK_URL` | n8n escalation webhook |
| `N8N_CALLBACK_SECRET` | Secret used to authenticate escalation callbacks |

Use unique local secrets and API keys. Never commit `.env` or real credentials to Git.

## 8. Run with Docker Compose

Build and start the application:

```bash
docker compose up --build -d
```

Check the running containers:

```bash
docker compose ps
```

Check application health:

```bash
curl http://localhost:8000/health
```

Expected healthy response:

```json
{
  "status": "healthy",
  "database": "connected"
}
```

Open the dashboard:

http://localhost:8000/dashboard/

The application is configured to expose its local web interface on port `8000`.

## 9. Seed the Database

Run the seed scripts from the application container after the database and application are running.

Seed customers, orders, and users:

```bash
docker compose exec app /app/.venv/bin/python scripts/seed_core.py
```

Seed knowledge base articles and generate embeddings:

```bash
docker compose exec app /app/.venv/bin/python scripts/seed_articles.py
```

Seed synthetic support tickets:

```bash
docker compose exec app /app/.venv/bin/python scripts/seed_tickets.py
```

The article seeding step requires the configured embedding model to be available through Ollama.

## 10. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/login` | Authenticate a user |
| GET | `/auth/me` | Retrieve the current user |
| POST | `/auth/logout` | End the current session |
| GET | `/health` | Application and database health |
| GET | `/tickets` | List support tickets |
| POST | `/tickets/{ticket_id}/process` | Process a support ticket |
| GET | `/approvals` | List approval requests |
| POST | `/approvals/{approval_id}/decide` | Approve or reject a request |
| POST | `/internal/n8n/escalation` | Receive an n8n escalation callback |

## 11. Authentication and Approval

The application supports authenticated users with role-based permissions.

The demo roles include:

- **Support agent:** Processes tickets and performs permitted support operations.
- **Support lead:** Reviews and decides approval requests.

Sensitive operations are subject to authorization checks.

For example, a high-value refund requires approval from an authorized support lead.

Approval records and relevant actions are audited.

An approval records authorization; it does not itself transfer money or execute a payment-provider refund.

## 12. n8n Escalation Workflow

The application integrates with n8n to support high-priority ticket escalation.

The workflow can:

1. Receive an escalation webhook.
2. Send the escalation information to the FastAPI callback endpoint.
3. Allow the application to validate the callback.
4. Record the escalation event for auditing.

Actual email notifications through Microsoft Outlook are not currently implemented.

## 13. Testing

Run the automated test suite:

```bash
uv run pytest -q
```

Run Ruff checks:

```bash
ruff check .
```

Check formatting:

```bash
ruff format --check .
```

Compile the application and scripts:

```bash
python -m compileall -q app scripts
```

Validate the Docker Compose configuration:

```bash
docker compose config --quiet
```

## 14. Golden-Set Evaluation

The project includes a synthetic evaluation dataset:

```text
evaluations/golden_set.jsonl
```

Run the evaluation:

```bash
uv run python scripts/evaluate_golden_set.py
```

The evaluation compares model predictions against expected labels for intent, urgency, and sentiment.

A recorded run on the 20-example synthetic golden set achieved:

- Intent: 20/20
- Urgency: 20/20
- Sentiment: 20/20
- Failed examples: 0

These results describe one small synthetic evaluation set and should not be interpreted as a guarantee of real-world model accuracy.

## 15. Security and Privacy

Security considerations implemented in this project include:

- Password hashing and server-side session management.
- Role-based access checks.
- Restricted approval operations.
- Audit logging.
- Server-side customer and order permission checks.
- Callback authentication for n8n integration.
- Local LLM inference through Ollama.
- Environment-based configuration for secrets.

The project uses synthetic demonstration data.

Before production deployment, additional work is required, including HTTPS, secure cookie configuration, CSRF protection, production secret management, monitoring, and a formal security review.

See `docs/data-privacy.md` for further details.

## 16. Known Limitations and Future Enhancements

- Microsoft Outlook email notifications are not implemented.
- Payment-provider integration is not implemented.
- Refund approval does not execute a real financial transaction.
- The golden-set evaluation uses a small synthetic dataset.
- Production deployment requires additional security and operational hardening.

Potential future enhancements include:

- Email notifications for support leads.
- Additional evaluation datasets and model comparisons.
- More advanced escalation and reporting workflows.
- Production monitoring and deployment automation.
- Integration with real customer support platforms.

## 17. Project Documentation

Additional project documents are available in `docs/`:

- `requirements.md` — functional and non-functional requirements.
- `acceptance-criteria.md` — acceptance criteria.
- `assumptions.md` — project assumptions.
- `data-privacy.md` — data handling and privacy considerations.
- `ai-use-log.md` — AI usage documentation.

---

**Project:** Customer Support Ticket Triage Agent
**Purpose:** AI-assisted customer support triage with retrieval, verification, controlled actions, and human approval.
