# Refund Eligibility

- Article ID: KB-008
- Category: Refunds
- Source: Synthetic Customer Support Knowledge Base
- Status: Active

## Standard Refund Eligibility

For this POC, standard refund evaluation uses the following rules:

1. The order must belong to the customer.
2. The order status must be delivered or returned.
3. The delivery date must be within 30 days.
4. The item condition must be new or opened.

Refund eligibility is calculated by application business logic, not by the language model.

## Refunds Requiring Manual Review

Damaged items require manual support review.

Orders outside the 30-day window or with unsupported statuses are not eligible under the standard refund flow.

The support agent should explain the verified eligibility result and its reason.

## POC Scope

These are configurable synthetic POC assumptions, not confirmed retailer refund policies.
