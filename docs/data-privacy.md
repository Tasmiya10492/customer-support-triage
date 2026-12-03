
# Data Privacy and Security

## 1. Purpose

This document describes the privacy and security controls planned for the Customer Support Ticket Triage Agent POC.

The POC will use synthetic data and will not connect to real customer or retailer production systems.

## 2. Data Used in the POC

1. All customer names will be fictional.
2. All customer email addresses will be synthetic.
3. All order IDs and order details will be generated for testing.
4. All support tickets will be synthetic.
5. Knowledge Base articles will contain sample policies written for this POC.
6. No real customer records, payment details or confidential business information will be used.

## 3. Local AI and Data Handling

1. The application will use a locally running LLM through Ollama.
2. The application will not intentionally send customer or ticket data to cloud AI platforms.
3. Synthetic ticket and order data will be used during development and demonstrations.
4. AI prompts will contain only the information needed for the current task.
5. The application will not include unrelated customer records in an LLM prompt.
6. External integrations must be reviewed before they are allowed to process application data.

**Important:** Using a local LLM does not automatically make the entire application private. Logs, databases, workflow tools, backups and external integrations must also be reviewed.

## 4. Customer Data Access Controls

1. Customers can access only their own tickets and orders.
2. Support agents can access only tickets assigned to their permitted queue.
3. Support leads can access tickets and escalations within their authorized scope.
4. Access permissions will be checked on the server side.
5. Customer and tenant permissions will be applied during retrieval, before restricted information reaches the LLM.
6. Unauthorized access attempts will be denied and recorded safely.

## 5. Knowledge Base Retrieval Security

1. Knowledge Base documents will have access metadata where required.
2. Retrieval queries will apply the user's permissions.
3. Restricted document sections will not be passed to the LLM.
4. Generated replies will cite the source document and section.
5. The application will abstain when no sufficiently relevant permitted information is found.

## 6. Secrets and Configuration

1. API keys, passwords and other secrets will not be committed to Git.
2. Environment-specific settings will be stored outside source code.
3. A `.env.example` file will contain placeholder values only.
4. The actual `.env` file will be excluded through `.gitignore`.
5. Secrets will not be printed in application logs.

## 7. Logging and Audit

1. Application logs will record useful operational events.
2. Logs will avoid storing passwords, API keys and unnecessary personal information.
3. Approval and rejection decisions will be recorded.
4. Escalation events will be recorded.
5. Unauthorized access attempts will be recorded without exposing restricted data.
6. Logs will not be treated as a substitute for access control.

## 8. Human Approval and Consequential Actions

1. AI-generated replies will remain drafts until an authorized support agent approves them.
2. Refund actions will require the appropriate human approval.
3. Refunds above the configured ₹5,000 example threshold will require support-lead approval.
4. The AI agent will not independently send customer replies or complete refunds.
5. Approval decisions will be recorded with the decision maker and timestamp.

## 9. POC Limitations

1. This project is a demonstration and is not approved for production customer data.
2. The Mock Order API does not connect to a real retailer system.
3. No real payment processing will be performed.
4. No real customer emails will be sent.
5. Production deployment would require a separate security, privacy and compliance review.
