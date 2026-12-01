r"""Send many questions at once to a running server and report speed and errors.

Start the server first, with a high limit so the test is not rate limited:
  RATE_LIMIT_PER_MINUTE=100000 OFFLINE_DELAY_MS=800 \
  uvicorn app.main:create_app --factory --no-access-log
Only test servers you own.
"""

import argparse
import os
import secrets
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import requests

from app.evaluation import percentile

HEADERS = {"X-Requested-With": "policydesk"}
QUESTION = "How many days of annual leave do I get?"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--email", default="asha@acme.example")
    parser.add_argument("--requests", type=int, default=200)
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--unique", action="store_true", help="avoid the cache")
    parser.add_argument("--p95-ms", type=float, default=3000)
    args = parser.parse_args()
    password = os.environ.get("DEMO_PASSWORD", "Demo-pass-123")
    login = requests.post(
        f"{args.url}/api/login",
        headers=HEADERS,
        timeout=10,
        json={"email": args.email, "password": password},
    )
    login.raise_for_status()
    local = threading.local()
    run = secrets.token_hex(3)  # new words each run, so old cache entries are missed

    def one(number: int) -> tuple[int, float]:
        if not hasattr(local, "session"):
            local.session = requests.Session()
            local.session.headers.update(HEADERS)
            local.session.cookies.update(login.cookies)
        question = f"{QUESTION} (ref {run}-{number})" if args.unique else QUESTION
        started = time.perf_counter()
        try:
            status = local.session.post(
                f"{args.url}/api/ask", json={"question": question}, timeout=60
            ).status_code
        except requests.RequestException:
            status = 0
        return status, (time.perf_counter() - started) * 1000

    began = time.perf_counter()
    with ThreadPoolExecutor(args.concurrency) as pool:
        results = list(pool.map(one, range(args.requests)))
    seconds = time.perf_counter() - began
    times = [ms for _, ms in results]
    codes = Counter(status for status, _ in results)
    errors = sum(n for status, n in codes.items() if status != 200)
    p95 = percentile(times, 95)
    print(f"requests {args.requests}, concurrency {args.concurrency}, unique={args.unique}")
    print(f"throughput {args.requests / seconds:.1f} per second")
    print(
        f"p50 {percentile(times, 50):.0f} ms   p95 {p95:.0f} ms   "
        f"p99 {percentile(times, 99):.0f} ms"
    )
    print(f"status codes {dict(codes)}")
    good = errors == 0 and p95 <= args.p95_ms
    print("PASS" if good else f"FAIL (errors {errors}, p95 target {args.p95_ms:.0f} ms)")
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
