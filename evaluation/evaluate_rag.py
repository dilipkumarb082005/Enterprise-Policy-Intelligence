
import re
import json
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

API_URL = "http://127.0.0.1:8000/query"

OUTPUT_PATH = Path("evaluation/results/rag_evaluation.json")

NO_ANSWER = "The information was not found in the provided policies."


# Detect known missing-space errors.
# Each alternative detects a joined phrase in the raw answer.

SPACING_ERROR_PATTERN = re.compile(
    r"fromtheir"
    r"|totheir"
    r"|theirmanager"
    r"|beforeworking"
    r"|manageratleast"
    r"|managerat"
    r"|atleast"
    r"|leaveper"
    r"|leavefor"
    r"|approvalfrom"
    r"|availableduring"
    r"|standardworkinghours"
    r"|workinghours"
    r"|annualleave"
    r"|sickleave"
    r"|emergencyleave"
    r"|carryforward",
    re.IGNORECASE
)


# --------------------------------------------------
# 2. Evaluation test cases
# --------------------------------------------------

evaluation_tests = [
    {
        "id": 1,
        "category": "Exact fact",
        "question": "How many annual leave days are employees entitled to?",
        "expected": "20 days of annual leave per calendar year.",
        "required_terms": [
            "20 days",
            "annual leave",
            "calendar year"
        ]
    },
    {
        "id": 2,
        "category": "Ambiguous",
        "question": "How much leave can I take?",
        "expected": "20 days of annual leave per calendar year.",
        "required_terms": [
            "20 days",
            "annual leave",
            "calendar year"
        ]
    },
    {
        "id": 3,
        "category": "Multi-policy",
        "question": (
            "What are the requirements for taking leave "
            "while working remotely?"
        ),
        "expected": (
            "Leave requests require 3 working days of advance "
            "notice, except for unexpected emergencies. "
            "Remote work requires eligibility and manager approval."
        ),
        "required_terms": [
            "3 working days",
            "planned leave",
            "emergency",
            "manager",
            "working remotely",
            "working hours"
        ]
    },
    {
        "id": 4,
        "category": "Specific fact",
        "question": (
            "How many unused annual leave days can be carried forward?"
        ),
        "expected": "Up to 5 unused annual leave days.",
        "required_terms": [
            "5 unused annual leave days",
            "following calendar year"
        ]
    },
    {
        "id": 5,
        "category": "Sick leave",
        "question": (
            "How many sick leave days are employees entitled to?"
        ),
        "expected": "10 days of sick leave per calendar year.",
        "required_terms": [
            "10 days",
            "sick leave",
            "calendar year"
        ]
    },
    {
        "id": 6,
        "category": "Out of scope",
        "question": "What is today's weather?",
        "expected": NO_ANSWER,
        "required_terms": []
    },
    {
        "id": 7,
        "category": "Unsupported fact",
        "question": "What is the maternity leave policy?",
        "expected": NO_ANSWER,
        "required_terms": []
    }
]


# --------------------------------------------------
# 3. Call the FastAPI endpoint
# --------------------------------------------------

def query_api(question):
    """Send a question to the RAG API and validate its response."""

    payload = json.dumps({
        "question": question
    }).encode("utf-8")

    request = urllib.request.Request(
        API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        response_body = response.read().decode("utf-8")
        actual = json.loads(response_body)

    if not isinstance(actual, dict):
        raise ValueError("API response must be a JSON object.")

    if "answer" not in actual:
        raise ValueError(
            "API response does not contain an 'answer' field."
        )

    answer = actual["answer"]

    if not isinstance(answer, str):
        raise ValueError("The API 'answer' field must be a string.")

    sources = actual.get("sources", [])

    if not isinstance(sources, list):
        raise ValueError("The API 'sources' field must be a list.")

    return answer, sources


# --------------------------------------------------
# 4. Evaluate one test
# --------------------------------------------------

def evaluate_test(test):
    """Evaluate an API response against the test criteria."""

    result = {
        "id": test["id"],
        "category": test["category"],
        "question": test["question"],
        "expected": test["expected"],
        "required_terms": test["required_terms"],
        "actual": "",
        "sources": [],
        "http_success": False,
        "passed": False,
        "missing_terms": [],
        "spacing_errors": [],
        "error": None
    }

    try:
        answer, sources = query_api(test["question"])

        # Preserve the exact answer returned by the API.
        result["actual"] = answer
        result["sources"] = sources
        result["http_success"] = True

        # Normalize case and repeated whitespace for term checks.
        actual_normalized = " ".join(answer.casefold().split())

        # Find spacing errors in the original answer.
        spacing_errors = SPACING_ERROR_PATTERN.findall(answer)

        result["spacing_errors"] = sorted({
            error.casefold() for error in spacing_errors
        })

        # Check required terms.
        required_terms = test["required_terms"]

        if required_terms:
            missing_terms = [
                term
                for term in required_terms
                if term.casefold() not in actual_normalized
            ]

            result["missing_terms"] = missing_terms

            # A test passes only if required terms are present
            # and no known spacing errors are detected.
            result["passed"] = (
                not missing_terms
                and not result["spacing_errors"]
            )

        else:
            # Unsupported questions must return the exact fallback.
            expected_normalized = " ".join(
                test["expected"].casefold().split()
            )

            result["passed"] = (
                actual_normalized == expected_normalized
                and not result["spacing_errors"]
            )

    except urllib.error.HTTPError as error:
        result["error"] = f"HTTP {error.code}: {error.reason}"

    except urllib.error.URLError as error:
        result["error"] = (
            f"Could not connect to API: {error.reason}"
        )

    except TimeoutError:
        result["error"] = "API request timed out."

    except (json.JSONDecodeError, ValueError) as error:
        result["error"] = f"Invalid API response: {error}"

    except Exception as error:
        result["error"] = f"{type(error).__name__}: {error}"

    return result


# --------------------------------------------------
# 5. Run all evaluation tests
# --------------------------------------------------

def run_evaluation():
    """Run all tests and save the evaluation report."""

    results = []

    print("=" * 65)
    print("ENTERPRISE POLICY INTELLIGENCE - RAG EVALUATION")
    print("=" * 65)
    print(f"API endpoint: {API_URL}")
    print(f"Total test cases: {len(evaluation_tests)}")

    for test in evaluation_tests:
        result = evaluate_test(test)
        results.append(result)

        if not result["http_success"]:
            status = "ERROR"
        elif result["passed"]:
            status = "PASS"
        else:
            status = "FAIL"

        print(
            f"\nTest {result['id']}: "
            f"{result['category']} [{status}]"
        )
        print(f"Question: {result['question']}")
        print(f"Expected: {result['expected']}")
        print(f"Actual:   {result['actual'] or 'No answer returned'}")
        print(f"Sources:  {len(result['sources'])}")

        if result["missing_terms"]:
            print(
                "Missing required terms: "
                + ", ".join(result["missing_terms"])
            )

        if result["spacing_errors"]:
            print(
                "Spacing errors detected: "
                + ", ".join(result["spacing_errors"])
            )

        if result["error"]:
            print(f"Error: {result['error']}")

    # --------------------------------------------------
    # 6. Calculate evaluation summary
    # --------------------------------------------------

    total = len(results)

    successful_requests = sum(
        result["http_success"] for result in results
    )

    passed = sum(
        result["passed"] for result in results
    )

    failed = sum(
        result["http_success"] and not result["passed"]
        for result in results
    )

    errors = sum(
        not result["http_success"] for result in results
    )

    pass_rate = passed / total * 100 if total else 0.0

    summary = {
        "total_tests": total,
        "successful_requests": successful_requests,
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "evaluation_method": (
            "Required-term and spacing-error checks for Tests 1-5; "
            "exact fallback and spacing-error checks for Tests 6-7"
        ),
        "pass_rate_percent": round(pass_rate, 2)
    }

    # --------------------------------------------------
    # 7. Save results to JSON
    # --------------------------------------------------

    report = {
        "project": "Enterprise Policy Intelligence",
        "evaluation_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "api_url": API_URL,
        "summary": summary,
        "results": results
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    # --------------------------------------------------
    # 8. Display final summary
    # --------------------------------------------------

    print("\n" + "=" * 65)
    print("EVALUATION SUMMARY")
    print("=" * 65)
    print(f"Total tests:       {total}")
    print(f"Successful calls:  {successful_requests}")
    print(f"Passed:            {passed}")
    print(f"Failed:            {failed}")
    print(f"API errors:        {errors}")
    print(f"Pass rate:         {pass_rate:.2f}%")
    print(f"Report saved to:   {OUTPUT_PATH.resolve()}")
    print("=" * 65)

    return report


# --------------------------------------------------
# 9. Entry point
# --------------------------------------------------

if __name__ == "__main__":
    run_evaluation()
