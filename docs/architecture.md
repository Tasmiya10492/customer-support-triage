# System Architecture

## 1. Overview

The Customer Support Ticket Triage Agent is a locally hosted, human-in-the-loop application.

It combines a FastAPI backend, PostgreSQL with pgvector, local Ollama models, a browser dashboard, and n8n workflow automation.

## 2. Architecture Diagram

```mermaid
flowchart TD
    Agent[Support Agent / Support Lead]
    UI[Web Dashboard]
    API[FastAPI Application]

    Auth[Authentication and RBAC]
    Classifier[Ticket Classifier]
    RAG[RAG Retrieval]
    Answer[Response Generator]
    Tools[Customer and Order Tools]
    Approval[Human Approval Workflow]

    DB[(PostgreSQL + pgvector)]
    Ollama[Ollama - Chat and Embedding Models]
    N8N[n8n Escalation Workflow]
    Audit[Audit Records]

    Agent --> UI
    UI --> API
    API --> Auth
    API --> Classifier
    Classifier --> Ollama
    API --> RAG
    RAG --> DB
    RAG --> Ollama
    API --> Tools
    Tools --> DB
    API --> Answer
    Answer --> Ollama
    API --> Approval
    Approval --> DB
    API --> N8N
    N8N --> API
    API --> Audit
    Audit --> DB

## 3. Component Responsibilities

| Component | Responsibility |
|---|---|
| Web dashboard | User interface for ticket processing and approvals |
| FastAPI | Application endpoints and workflow coordination |
| Authentication | Login, sessions, and user identity |
| Role-based access control | Restricts operations according to user permissions |
| Classifier | Predicts ticket intent, urgency, and sentiment |
| Ollama | Runs local chat and embedding models |
| RAG | Retrieves relevant knowledge base sections |
| PostgreSQL | Stores users, customers, orders, tickets, and approvals |
| pgvector | Supports vector similarity search |
| Response generator | Creates evidence-grounded reply drafts |
| Approval workflow | Controls restricted actions |
| n8n | Handles high-priority escalation automation |
| Audit records | Stores important workflow and approval events |

## 4. Ticket Processing Flow

1. A support agent authenticates through the dashboard.
2. The agent selects a ticket.
3. FastAPI checks the user's permissions.
4. The classifier produces structured ticket classification.
5. RAG retrieves relevant knowledge base sections.
6. Customer and order tools retrieve authorized business context.
7. The response generator prepares a grounded reply.
8. Sensitive actions are submitted to the approval workflow.
9. High-priority tickets can trigger n8n escalation.
10. Relevant actions are recorded for auditing.

## 5. Knowledge Base Retrieval

Knowledge base articles are stored as Markdown files.

The article seeding process parses article sections, generates embeddings through Ollama, and stores searchable chunks in PostgreSQL using pgvector.

At query time, the application retrieves relevant sections and uses them as evidence for response generation.

If sufficient evidence is unavailable, the application can abstain instead of inventing policy information.

## 6. Human Approval and Security

The application separates support-agent and support-lead permissions.

Restricted operations are checked server-side. Approval decisions are recorded, and unauthorized users cannot perform actions reserved for support leads.

Approval represents authorization only. The POC does not integrate with a real payment provider or execute financial transfers.

## 7. External Integration

n8n receives escalation events through a webhook and calls the application's internal escalation callback.

The callback uses a configured shared secret for authentication.

Actual Outlook email notification is not currently implemented.

## 8. Deployment

Docker Compose runs the application and PostgreSQL database.

The FastAPI container communicates with PostgreSQL over the Compose network and reaches the host Ollama service through the configured host gateway.

The dashboard is exposed locally on port 8000.
