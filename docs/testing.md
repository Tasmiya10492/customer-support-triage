# Testing and Evaluation

## 1. Testing Strategy

The project uses automated tests and a synthetic golden dataset to validate ticket classification and application behavior.

The testing strategy covers:

- Unit and integration tests
- Authentication and authorization
- Ticket classification and processing
- Approval workflow
- Knowledge base retrieval and response generation
- Code quality and formatting
- Golden-set classification evaluation

## 2. Automated Tests

Run the test suite from the project root:

    pytest -q

The command executes the automated tests and displays a concise summary.

The expected result for the current test suite is 22 passing tests.

## 3. Code Quality Checks

Run Ruff linting:

    ruff check .

Verify code formatting:

    ruff format --check .

Compile application and script files:

    python -m compileall -q app scripts

These checks help identify code-quality issues, formatting problems, and Python syntax errors.

## 4. Docker Configuration Validation

Validate the Docker Compose configuration:

    docker compose config --quiet

Check running services:

    docker compose ps

Check application health:

    curl -i --max-time 10 http://localhost:8000/health

The expected health response body is:

    {"status":"healthy","database":"connected"}

The application and PostgreSQL database should both report healthy status.

## 5. Golden-Set Evaluation

The project includes a synthetic golden dataset at:

    evaluations/golden_set.jsonl

It contains 20 representative ticket examples.

Run the evaluation from the project root:

    PYTHONPATH=. python scripts/evaluate_golden_set.py

The evaluation compares predicted intent, urgency, and sentiment against expected labels.

Results are written under:

    evaluations/results/

The recorded evaluation achieved 20/20 matches for intent, urgency, and sentiment with the tested model.

This result applies only to the 20-example synthetic sample and does not establish general production accuracy.

## 6. Interpreting Results

- Passing tests indicate that the tested application behaviors passed.
- Ruff checks identify linting and formatting issues.
- Docker health checks confirm application and database connectivity.
- Golden-set results provide a repeatable classification quality check.

## 7. Testing Limitations

The golden dataset is small and synthetic. It does not represent every real-world customer message, language, or edge case.

Further testing with representative, privacy-protected support data is required before production deployment.

## 8. Recommended Validation Sequence

Run the following commands in order from the project root:

    pytest -q
    ruff check .
    ruff format --check .
    python -m compileall -q app scripts
    docker compose config --quiet
    docker compose ps
    curl -i --max-time 10 http://localhost:8000/health
    PYTHONPATH=. python scripts/evaluate_golden_set.py
