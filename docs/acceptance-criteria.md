
# Acceptance Criteria

## 1. Purpose

This document defines the expected behavior of the Customer Support Ticket Triage Agent POC.

Each scenario will be tested using synthetic data.

## 2. Ticket Classification

### AC-01: Classify a support ticket

**Given:** A customer submits a support ticket.

**When:** The application processes the ticket.

**Then:**
- The ticket receives an intent label.
- The ticket receives a priority level: low, medium or high.
- The ticket receives a sentiment label.
- The application provides a short classification reason.
- The output follows the required structured format.

## 3. Order Lookup and Customer Permissions

### AC-02: Retrieve an order

**Given:** A customer provides a valid order ID belonging to them.

**When:** The application calls the Mock Order API.

**Then:**
- The order details are retrieved.
- The order status and amount are displayed.
- The retrieved information belongs to the requesting customer.

### AC-03: Prevent unauthorized order access

**Given:** A customer provides an order ID belonging to another customer.

**When:** The application attempts to retrieve the order.

**Then:**
- Access is denied.
- Another customer's order information is not returned.
- Restricted information is not included in the LLM context.
- The attempt is recorded for audit purposes.

## 4. Refund Eligibility

### AC-04: Approve an eligible low-value refund

**Given:** An order satisfies the configured refund rules and the refund amount is within the support agent's approval limit.

**When:** The agent checks refund eligibility.

**Then:**
- The application evaluates the refund using Python business rules.
- The eligibility result and reason are displayed.
- A refund approval request is created.
- The support agent must approve before the refund action is completed.

### AC-05: Require support-lead approval

**Given:** An order satisfies the configured refund rules but its refund amount is above ₹5,000.

**When:** A refund approval request is created.

**Then:**
- The request is routed to the support-lead approval queue.
- The support agent cannot approve it independently.
- The support lead must approve or reject the request.
- The decision is recorded.

### AC-06: Reject an ineligible refund

**Given:** An order does not satisfy one or more configured refund rules.

**When:** The application checks refund eligibility.

**Then:**
- The refund is marked ineligible.
- The reason is displayed.
- The application does not create an executable refund action.
- The customer receives an explanation draft based on the refund policy.

## 5. Knowledge Base and RAG

### AC-07: Generate a grounded reply

**Given:** A ticket has relevant information in the Knowledge Base.

**When:** The application retrieves the relevant article sections and generates a reply.

**Then:**
- The draft uses the retrieved policy information.
- Every Knowledge Base article used is cited.
- Citations include the source document and section.
- The reply does not invent unsupported policy information.

### AC-08: Abstain when information is unavailable

**Given:** A customer asks a question that is not answered by the Knowledge Base.

**When:** The application searches for relevant information.

**Then:**
- The application does not invent an answer.
- It clearly indicates that the information could not be found.
- The ticket is flagged for human review.

## 6. Human Approval

### AC-09: Require approval before sending a reply

**Given:** The AI has generated a customer reply draft.

**When:** The draft is displayed to the support agent.

**Then:**
- The draft can be reviewed and edited.
- The reply remains in pending status until approval.
- The reply is not sent automatically.
- The approval decision is recorded.

### AC-10: Record approval decisions

**Given:** An authorized human reviews a pending action.

**When:** They approve or reject it.

**Then:**
- The decision is recorded.
- The decision maker and timestamp are stored.
- The action status is updated.
- Unauthorized users cannot approve the action.

## 7. Escalation Workflow

### AC-11: Escalate urgent tickets

**Given:** A ticket is classified as high urgency or has negative sentiment requiring escalation.

**When:** The workflow processes the ticket.

**Then:**
- The ticket is routed to the escalation queue.
- The support lead receives a notification.
- The escalation event is recorded.

## 8. Application Quality

### AC-12: Validate structured LLM output

**Given:** The LLM returns a classification or response.

**When:** The application validates the output.

**Then:**
- Valid output is accepted.
- Invalid output is rejected.
- A repair retry is attempted where appropriate.
- Repeated failure is handled safely.

### AC-13: Handle tool failures

**Given:** The Mock Order API or another tool is unavailable or times out.

**When:** The agent attempts to use that tool.

**Then:**
- The failure is handled without crashing the application.
- The application does not invent missing order information.
- A safe error is displayed or the ticket is flagged for human review.

## 9. Evaluation

### AC-14: Run the golden evaluation set

**Given:** At least 15 synthetic evaluation cases are available.

**When:** The evaluation script runs.

**Then:**
- Each case is processed.
- Actual results are compared with expected results.
- Classification, refund decisions and citations are checked.
- Results are saved in the evaluations/results directory.
