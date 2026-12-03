
# Customer Support Ticket Triage Agent

## 1. Project Overview

The Customer Support Ticket Triage Agent is a proof of concept (POC) for an e-commerce retailer that receives approximately 500 customer support tickets per day through email and web forms.

The retailer has a 15-person support team and a help-center knowledge base containing approximately 60 articles about shipping, returns, refunds, payments and account issues.

The purpose of this application is to help support agents process customer tickets faster by classifying tickets, retrieving order information, searching relevant help-center articles and drafting customer replies.

The application must keep humans in control of customer communication and refund decisions.

## 2. Business Problem

Support agents currently need to:

- Read each customer support ticket.
- Open the order system to find order details.
- Search the help center for relevant policies.
- Prepare a response manually.
- Decide whether a refund request follows the written policy.

This manual process can delay urgent customer requests and may result in refunds being issued outside policy.

## 3. Project Objective

Build a working POC that:

- Automatically classifies incoming support tickets.
- Retrieves order details from a mock order API.
- Checks refund eligibility using written refund rules.
- Searches the knowledge base for relevant information.
- Generates customer reply drafts with source citations.
- Enforces role-based access to tickets and customer information.
- Requires human approval before sending replies or completing refunds.
- Routes urgent tickets and high-value refund requests for escalation.
- Provides a simple web dashboard for support agents and support leads.

## 4. Application Users

### Support Agent

- Views tickets assigned to their queue.
- Reviews ticket classification and order context.
- Reviews and edits AI-generated reply drafts.
- Approves or rejects refunds within their permitted limit.
- Approves a reply before it is sent.

### Support Lead

- Views all support queues.
- Handles escalated tickets.
- Approves refund requests above the support-agent limit.
- Reviews approval decisions and escalation details.

### Customer (Simulated)

- Submits support tickets.
- Can access only their own orders and tickets.
- Receives a response only after the required human approval.

## 5. Functional Requirements

### FR-01: Ticket Classification

The system must classify each ticket with structured output containing:

- Intent (refund, return, shipping, payment issue, account issue, etc.).
- Urgency (low, medium or high).
- Sentiment.
- A short reason for the classification.

### FR-02: Order Lookup

The application must provide a get_order tool that retrieves order information using an order ID or customer email from a mock order API.

### FR-03: Refund Eligibility

The application must provide a check_refund_eligibility tool.

It must check the written refund policy, including:

- Refund time window.
- Item condition.
- Order status.

Refund eligibility must be determined by application business logic, not invented by the LLM.

### FR-04: Knowledge Base and RAG

The system must retrieve relevant help-center articles to support customer replies.

Generated replies must include citations identifying the source article and section.

If relevant information cannot be found, the system must say so instead of inventing an answer and must flag the ticket for human review.

### FR-05: Permission-Aware Access

Support agents must only see tickets assigned to their queue.

Support leads must be able to view all queues.

Customers must only access their own orders and tickets.

Access restrictions must be enforced before restricted information is passed to the LLM.

### FR-06: Human Approval

No customer reply may be sent without support-agent approval.

Refund requests above the example threshold of ₹5,000 must require support-lead approval.

Approval and rejection decisions must be recorded with the responsible person's identity and decision details.

### FR-07: Workflow Automation

An n8n or Langflow workflow must:

- Route high-urgency or negative-sentiment tickets for escalation.
- Route high-value refund requests to the support lead.
- Notify the relevant lead or approver.

### FR-08: Support Dashboard

The application must provide a simple web dashboard showing:

- Ticket queue.
- Ticket classification labels.
- Order context.
- AI-generated draft reply.
- Knowledge Base citations.
- Approval status.

The dashboard must support the relevant review and approval actions for authorised users.

## 6. Non-Functional Requirements

- Use FastAPI for the backend service.
- Use PostgreSQL with pgvector for document retrieval.
- Use a local LLM runtime for AI processing.
- Validate structured LLM output and retry repair when malformed.
- Include typed tool inputs, timeouts and error handling.
- Use permission filtering during retrieval.
- Include automated tests using pytest.
- Maintain clean linting using Ruff.
- Use structured application logging.
- Provide a golden evaluation set containing at least 15 cases.
- Provide clear setup instructions, seed data and an .env.example file.
- Never commit passwords, API keys or other secrets.

## 7. Synthetic POC Data

The POC will use synthetic data rather than real customer information.

Planned data:

- 20–30 synthetic help-center articles.
- 50–100 synthetic orders.
- 40–60 synthetic customer support tickets.
- At least 15 golden evaluation cases.

The mock orders should cover different order statuses and values.

## 8. Acceptance Scenarios

The application must demonstrate:

1. An urgent delayed-order ticket is classified correctly and receives a reply using order information and a cited shipping article.
2. An eligible low-value refund is drafted and approved by a support agent.
3. A refund above the configured threshold is escalated and requires support-lead approval.
4. A refund outside the written policy window is identified as ineligible with a policy citation.
5. An order belonging to another customer is not revealed.
6. A question not covered by the knowledge base is not answered with invented information and is flagged for human review.

## 9. Project Scope

This is a proof of concept using synthetic data and simulated business systems.

It is not a production integration with a real retailer's order-management system, payment gateway or customer email platform.
