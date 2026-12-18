# Q1 independent review

Seed 42 run 20261218T042826787463Z completed with 6 passed and 0 failed in 42.97 seconds. [Report](artifacts/final_run/20261218T042826787463Z/report.json) and [combined browser evidence](artifacts/final_run/20261218T042826787463Z/summary.json).

All six setup, call and teardown results passed. The summary matched the report and six event files. All nine PNGs opened at 1280 ? 720. The selected copy matches all 23 original files byte for byte. Seed 42 resets per case, so this run verifies delay enforcement at one selected value. The random range follows from the randint call in routes.py.

All tests are in tests/test_shop.py. Paths below use automation/ for observer.js, pages.py and routes.py. Evidence comes from the linked run's events.json files, final and loading PNGs, and execution logs. The three rows below use the parameter names of test_quantity.

| Test | Selected ms | Elapsed ms | First pointer-down ms | Double-click ms |
|---|---:|---:|---:|---:|
| test_quantity[valid] | 4940 | 4954.3 | 49.8 | 50.6 |
| test_quantity[fractional] | 4940 | 4958.7 | 54.2 | 55.1 |
| test_quantity[price] | 4940 | 4949.1 | 56.6 | 57.4 |

| Requirement | Implementation file | Test name | Execution evidence | Pass/fail | Missing work |
|---|---|---|---|---|---|
| Local independent components | app/main.py, app/static/index.html, listing.js, cart.js | test_quantity | Separate async modules and hash navigation on loopback | PASS | Single-origin simulation |
| Random 3000–6000 ms delay and URL | routes.py | test_quantity | GET /api/products, logged choices and measured intervals above | PASS | Scheduling overhead can extend elapsed time |
| Actual aria-busy transition | observer.js | test_quantity | Mutation old values and current values false → true → false | PASS | None |
| Skeleton appears and disappears | observer.js, pages.py | test_quantity | Two nodes, visible geometry, loading.png, then no skeleton and first selector ready | PASS | DOM measurement only |
| No fixed UI sleeps | routes.py, pages.py, observer.js | test_quantity, test_breaker | Source inspection and run logs. Scheduled delay applies only to the intercepted response. Playwright internally retries actionability | PASS | None |
| Asynchronous polling | observer.js | test_quantity | Ordered busy, loading, busy, gone events. Mutation wakeups and animation frames check performance.now deadlines | PASS | None |
| Double-click within 100 ms | observer.js, pages.py | test_quantity | Two trusted pointerdown/click pairs then trusted dblclick on first selector | PASS | Timing varies with host load |
| Bounded retries | pages.py | test_breaker | Three real 350 ms locator timeouts with pointer interception followed by CircuitOpen | PASS | None |
| Fresh locator after detachment | pages.py | test_retry_replaces_detached_target | Real blocked attempt, old node disconnected, two distinct locator objects, trusted double-click on replacement | PASS | Replacement occurs between attempts |
| Add and navigate | pages.py, app/static/listing.js | test_quantity | /#cart visible, listing hidden, Coastal tee M, stored quantity 1, total $24 | PASS | None |
| Update succeeds | app/main.py, app/static/cart.js | test_quantity[valid] | PUT quantity 2, accepted, Updated, $48, no console errors | PASS | Stateless backend |
| Actual corruption and payload proof | routes.py, pages.py | test_quantity[fractional], test_quantity[price] | Original 2 at 24.00. route.fulfill delivers 1.5 or price 0.01. Browser response and client received event match injected JSON | PASS | None |
| Client reaction | observer.js, tests/conftest.py | test_quantity[fractional], test_quantity[price] | Updating → visible rejection, console error Invalid cart response, rejected and settled events, no uncaught error | PASS | None |
| Safe validation | app/static/cart.js, pages.py | test_quantity[fractional], test_quantity[price] | No boundary mounted. Quantity 1, stored line and $24 unchanged, Update enabled | PASS | Alternative boundary UI not implemented |
| Silent failure detection | pages.py, tests/test_shop.py | test_hidden_rejection | CSS hides real rejection. Nonempty alert with alert_visible false triggers expected Silent failure assertion | PASS | Negative control intentionally hides feedback |
| Meaningful assertions and reporting | tests/test_shop.py, tests/conftest.py, summarize.py | All six cases | Independent expected values, browser events, before/after snapshots, phase outcomes and screenshots | PASS | None |

The two invalid replies are safe validation outcomes in this client because the user sees an explicit rejection and the invalid data never replaces the committed line. Console output alone would leave the user unable to tell whether the update succeeded. The hidden-alert test proves that failure is detected even when internal telemetry reports rejection.

Only installed Chrome was exercised. The timing origin is the observer callback, not display refresh. Recovery after obstruction is a separate resilience case and does not count as a checkout inside 100 ms. The assessment recording and submission documents were not evaluated.
