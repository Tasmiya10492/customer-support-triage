# AI Use Log

## 1. Purpose

This document records how AI tools were used during the development of the Customer Support Ticket Triage Agent proof of concept (POC).

AI assistance supported learning, planning, implementation, debugging, testing, evaluation, and documentation. Suggestions were reviewed and important implementation changes were validated locally.

## 2. AI Tools Used

| Tool | Purpose |
|---|---|
| ChatGPT | Understanding requirements, learning technical concepts, architecture planning, coding guidance, debugging, testing guidance, and documentation |
| Ollama | Running local language models for ticket classification, embeddings, and response generation |
| qwen3.5:2b | Local chat model used for classification and response generation |
| nomic-embed-text:latest | Local embedding model used for knowledge base retrieval |

## 3. AI Assistance Record

### Activity 1: Understanding the Capstone

- **Tool:** ChatGPT
- **Purpose:** Understand the business problem, requirements, acceptance scenarios, and expected deliverables.
- **Validation:** Compared the proposed scope and requirements with the capstone assignment.

### Activity 2: Understanding Technical Concepts

- **Tool:** ChatGPT
- **Purpose:** Learn about mock APIs, knowledge bases, retrieval-augmented generation (RAG), local LLMs, structured output, and human-in-the-loop workflows.
- **Validation:** Reviewed the concepts while implementing and testing the corresponding application components.

### Activity 3: Project Planning and Documentation

- **Tool:** ChatGPT
- **Purpose:** Structure requirements, assumptions, acceptance criteria, privacy documentation, and project documentation.
- **Validation:** Saved documents locally and checked their contents and headings.

### Activity 4: Application Implementation

- **Tools:** ChatGPT and Ollama
- **Purpose:** Support implementation of ticket classification, RAG retrieval, grounded response generation, database tools, authentication, role-based permissions, and approval workflows.
- **Validation:** Reviewed code, ran the application, and tested the implemented workflows.

### Activity 5: Debugging and Code Quality

- **Tool:** ChatGPT
- **Purpose:** Understand errors, troubleshoot integration issues, and improve implementation quality.
- **Validation:** Used pytest, Ruff, Python compilation checks, and Docker Compose configuration validation.

### Activity 6: Testing and Evaluation

- **Tools:** ChatGPT and Ollama
- **Purpose:** Develop and run automated tests and evaluate ticket classification against a synthetic golden dataset.
- **Validation:** Reviewed test results and compared model predictions with expected labels.

### Activity 7: Workflow Automation

- **Tools:** ChatGPT and n8n
- **Purpose:** Implement and test the high-priority ticket escalation workflow.
- **Validation:** Triggered escalation using a test ticket and checked the application callback and audit records.

## 4. Data Privacy

1. The POC uses synthetic demonstration data.
2. The chat and embedding models run locally through Ollama.
3. No real customer records are required for the demonstration.
4. Secrets and local environment configuration are kept outside version control.
5. Application permissions are enforced server-side.
6. External integrations and generated responses are subject to review.

## 5. Human Review and Validation

1. AI-generated suggestions are reviewed rather than treated as automatically correct.
2. Application behavior is checked against project requirements and acceptance criteria.
3. Code changes are validated using automated tests and code-quality tools.
4. Sensitive operations require the configured human approval workflow.
5. Evaluation results are interpreted within the limits of the synthetic dataset.

## 6. Ongoing Updates

This log may be updated when additional AI-assisted development, testing, evaluation, or documentation work is completed.

## 7. Personal Responsibility

I am responsible for understanding the project, reviewing AI-generated suggestions, validating the implementation, protecting project credentials, and explaining the final solution during the capstone presentation.
