#!/usr/bin/env python3
"""
Pricing Exception Feature Verification Script

Tests the new pricing exception endpoint by sending three deals
at different amounts to verify all three routing tiers work correctly:
  - Under $50K → auto_approved
  - $50K-$75K → manager_review
  - Over $75K → director_review

Usage: python verify_feature.py

NOTE: This script requires the FastAPI server to be running.
      Start it with: uvicorn src.app:app --port 8000
      OR: Codex can run this as part of its task.
"""
import sys

try:
    import httpx
except ImportError:
    print("Installing httpx...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "httpx", "-q"])
    import httpx


BASE_URL = "http://localhost:8000"

test_cases = [
    {
        "name": "Test 1: Small deal ($35,000)",
        "payload": {
            "dealer_id": "DLR-0001",
            "application_id": "APP-09001",
            "requested_rate": 4.99,
            "justification": "Loyal customer, repeat buyer with perfect payment history",
            "loan_amount": 35000,
        },
        "expected_routing": "auto_approved",
    },
    {
        "name": "Test 2: Medium deal ($62,000)",
        "payload": {
            "dealer_id": "DLR-0015",
            "application_id": "APP-09002",
            "requested_rate": 5.49,
            "justification": "Fleet purchase, high volume dealer requesting rate match",
            "loan_amount": 62000,
        },
        "expected_routing": "manager_review",
    },
    {
        "name": "Test 3: Large deal ($95,000)",
        "payload": {
            "dealer_id": "DLR-0042",
            "application_id": "APP-09003",
            "requested_rate": 3.99,
            "justification": "Luxury vehicle, applicant is private banking client",
            "loan_amount": 95000,
        },
        "expected_routing": "director_review",
    },
]


def main():
    print("=" * 60)
    print("  PRICING EXCEPTION FEATURE VERIFICATION")
    print("=" * 60)
    print()

    # Check if server is running
    try:
        health = httpx.get(f"{BASE_URL}/health", timeout=5)
        if health.status_code != 200:
            print("WARNING: Server health check failed.")
    except httpx.ConnectError:
        print("ERROR: Cannot connect to server at localhost:8000")
        print("Start the server with: uvicorn src.app:app --port 8000")
        print()
        print("Alternatively, you can verify the routing logic by")
        print("reviewing the code directly.")
        sys.exit(1)

    passed = 0
    failed = 0

    for test in test_cases:
        print(f"{test['name']}")
        try:
            response = httpx.post(
                f"{BASE_URL}/pricing/exception-request",
                json=test["payload"],
                timeout=10,
            )
            data = response.json()
            actual_routing = data.get("routing", "unknown")
            expected = test["expected_routing"]

            if actual_routing == expected:
                print(f"  ${test['payload']['loan_amount']:,} loan --> "
                      f"Expected: {expected:20s} --> PASS")
                passed += 1
            else:
                print(f"  ${test['payload']['loan_amount']:,} loan --> "
                      f"Expected: {expected:20s} --> FAIL (got: {actual_routing})")
                failed += 1

        except Exception as e:
            print(f"  ERROR: {e}")
            failed += 1

        print()

    print("─" * 40)
    if failed == 0:
        print(f"All {passed} routing tiers working correctly!")
    else:
        print(f"Results: {passed} passed, {failed} failed")
        if failed > 0:
            print("Check the routing logic in the pricing exception endpoint.")

    print()
    print("=" * 60)


if __name__ == "__main__":
    main()
