
# Project Assumptions

## 1. Purpose

This document records the assumptions and implementation decisions made while building the Customer Support Ticket Triage Agent POC.

These assumptions are not confirmed production policies from the retailer.

## 2. Data Assumptions

1. No real customer records will be used.
2. All customer names, email addresses, order IDs and ticket details will be synthetic.
3. The POC will contain 20–30 synthetic Knowledge Base articles.
4. The POC will contain 50–100 synthetic orders.
5. The POC will contain 40–60 synthetic support tickets.
6. The golden evaluation set will contain at least 15 test cases.

## 3. Order System Assumptions

1. The retailer's actual order-management system is unavailable for this POC.
2. A Mock Order API will simulate the order-management system.
3. The Mock Order API will return synthetic order information.
4. Orders will include different statuses, amounts and delivery details.
5. Customers will only be able to retrieve their own order information.


## 4. Refund Policy Assumptions

1. The actual retailer refund policy has not been provided.
2. Refund eligibility rules are configurable synthetic POC assumptions.
3. The standard refund window is 30 days from the delivery date.
4. Orders with status `delivered` or `returned` can proceed to the standard eligibility checks.
5. Items in `new` or `opened` condition are eligible for standard refund evaluation.
6. Damaged items require manual support review.
7. Orders outside the 30-day window or with other statuses are not eligible under the standard refund flow.
8. ₹5,000 is the example refund approval threshold.
9. Refunds above ₹5,000 require support-lead approval.
10. Refund eligibility is determined using Python business logic.
11. The LLM will not independently decide whether a refund is eligible.
12. These rules are demonstration assumptions, not confirmed retailer policy.


## 5. AI and Privacy Assumptions

1. The application will use a local AI runtime.
2. Customer data will not be sent to cloud AI platforms.
3. Synthetic data will be used for development and testing.
4. AI-generated classifications and replies will be validated.
5. Unsupported Knowledge Base questions will be flagged for human review.
6. The AI will prepare drafts but will not independently send customer replies or complete refunds.

## 6. Application and Technology Assumptions

1. FastAPI will provide the backend API.
2. PostgreSQL with pgvector will store and retrieve Knowledge Base content.
3. A local LLM will handle ticket classification and reply drafting.
4. A simple web dashboard will provide the support queue interface.
5. n8n will handle escalation and notification workflow automation.
6. Docker Compose or documented setup steps will be provided.

## 7. Human Approval Assumptions

1. Support agents can review and approve customer reply drafts.
2. Support agents can approve or reject refunds within their configured limit.
3. Support leads can approve or reject refunds above the configured threshold.
4. Every approval or rejection will be recorded.
5. No consequential action will be completed without the required human approval.

## 8. Limitations

1. This is a POC, not a production deployment.
2. No real payment gateway integration will be implemented.
3. No real customer email sending integration will be implemented.
4. The Mock Order API will not connect to a retailer's production systems.
5. Synthetic policies and data will be used to demonstrate the workflow.
