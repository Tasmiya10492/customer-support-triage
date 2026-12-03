# Customer Support Ticket Triage Agent - Demo Script

## 1. Demo Objective

Demonstrate how the Customer Support Ticket Triage Agent helps support teams classify customer tickets, retrieve relevant knowledge base information, prepare responses, and manage restricted actions through human approval.

The project is a proof of concept using local AI models and synthetic support data.

## 2. Demo Preparation

Before starting:

- Start Docker Desktop.
- Start the application and database.
- Verify that both containers are healthy.
- Verify that Ollama is running.
- Confirm that the chat and embedding models are available.
- Start n8n if demonstrating escalation.
- Open the application dashboard.
- Keep authorized demo account credentials private.

Start the services:

    cd ~/customer-support-triage
    docker compose up -d

Check service status:

    docker compose ps

Check application health:

    curl -i http://localhost:8000/health

Open the dashboard:

    http://localhost:8000/dashboard/

## 3. Introduction

Suggested explanation:

"The Customer Support Ticket Triage Agent is an AI-powered proof of concept designed to help support teams process customer tickets more efficiently.

It combines structured ticket classification, retrieval-augmented generation, customer and order tools, role-based access control, and human approval.

The application uses FastAPI, PostgreSQL with pgvector, Ollama, and n8n."

## 4. Demonstrate Authentication

1. Open the dashboard.
2. Log in using an authorized support-agent demo account.
3. Show the logged-in user's identity and role.
4. Explain that authentication is session-based.
5. Explain that access to restricted operations is controlled by user roles.

Suggested explanation:

"Different users have different permissions. A support agent can process tickets, while restricted approval operations are reserved for support leads."

Do not display passwords, session tokens, API keys, or callback secrets.

## 5. Demonstrate Ticket Classification

1. Open the ticket dashboard.
2. Select a representative customer ticket.
3. Start ticket processing.
4. Show the predicted intent, urgency, and sentiment.

Suggested explanation:

"The local language model classifies the customer's message into structured fields. These classifications help support teams understand the type and priority of each request."

Examples of supported intent categories include delivery, refund, return, cancellation, payment, damaged item, complaint, and other.

## 6. Demonstrate Knowledge Base Retrieval

1. Open the processed ticket details.
2. Show the retrieved knowledge base information.
3. Point out the article citations.
4. Explain how retrieved information supports the proposed response.

Suggested explanation:

"The application uses retrieval-augmented generation. Knowledge base articles are divided into chunks, embedded using a local embedding model, and stored in PostgreSQL with pgvector.

When a ticket is processed, relevant sections are retrieved and used as context for the response.

If the available information is insufficient, the application can abstain rather than invent an answer."

## 7. Demonstrate Customer and Order Tools

1. Select a ticket that has customer and order information.
2. Show the retrieved customer or order context.
3. Explain how the application uses this information while preparing its response.

Suggested explanation:

"The agent can retrieve relevant business information through application tools. Database access is restricted according to the authenticated user's permissions."

Use synthetic demonstration records only.

## 8. Demonstrate Human Approval

1. Log in as a support agent.
2. Open a ticket requiring a restricted action.
3. Show that the action requires approval.
4. Log in as an authorized support lead.
5. Open the approval queue.
6. Review the pending request.
7. Approve or reject it as appropriate for the demonstration.
8. Show the resulting approval status.

Suggested explanation:

"The application does not allow the AI agent to independently execute restricted operations. A human support lead must review and authorize the action."

Approval records demonstrate authorization. They do not represent an actual payment or refund transaction.

## 9. Demonstrate n8n Escalation

1. Open the n8n interface.
2. Show the Customer Support Ticket Escalation workflow.
3. Explain the webhook-based integration.
4. Show a successful escalation execution if available.
5. Explain how the application records the escalation event.

Suggested explanation:

"High-priority tickets can trigger an n8n workflow. n8n communicates with the FastAPI application through a protected callback.

The current implementation demonstrates escalation automation and audit logging. Actual Outlook email notification is not implemented."

Do not expose webhook credentials or callback secrets.

## 10. Demonstrate Audit Records

Show the relevant audit records available in the application or database.

Explain that important workflow events, escalation activity, and approval decisions are recorded for traceability.

Do not display passwords, session tokens, secrets, or unnecessary customer information.

## 11. Demonstrate Testing and Evaluation

Explain that the project includes automated tests and a synthetic golden dataset.

The automated test suite previously completed with 22 passing tests.

The latest golden-set evaluation used qwen3.5:2b and produced:

| Classification | Correct | Accuracy |
|---|---:|---:|
| Intent | 20/20 | 100% |
| Urgency | 20/20 | 100% |
| Sentiment | 20/20 | 100% |

These results apply only to the 20 synthetic evaluation examples. They do not establish general production accuracy.

The latest result file is:

    evaluations/results/golden_set_results.json

## 12. Conclusion

Suggested explanation:

"This project demonstrates an end-to-end AI-assisted customer support workflow.

It combines classification, RAG, business-data retrieval, access control, human approval, escalation automation, and audit logging.

The system is designed to assist support agents while keeping sensitive decisions under human control.

The current implementation is a local proof of concept and requires further security, monitoring, and deployment work before production use."

## 13. Post-Demo Checklist

- Log out of the dashboard.
- Close any demonstration sessions.
- Stop services if they are no longer required.
- Preserve the PostgreSQL volume and existing data.
- Do not share environment files or credentials.
