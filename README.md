# Fieldwork Supply | Frugal Q1

This local shop exercises Frugal Q1 loading races and corrupted cart responses. FastAPI and Uvicorn serve independent JavaScript listing and cart modules. Python Playwright drives Chrome through pytest and pytest-asyncio.

## Review the selected run

[Report](artifacts/final_run/20261218T042826787463Z/report.json) ? [Summary](artifacts/final_run/20261218T042826787463Z/summary.json) ? [Screenshots and logs](artifacts/final_run/20261218T042826787463Z/) ? [Requirement audit](AUDIT.md)

Expected result is six passing cases. The selected seed 42 run passed all six in 42.97 seconds. The valid update reaches $48.00. Both corruptions preserve $24.00 and display a rejection. The three controls cover hidden feedback, exhausted retries and successful retry after replacement. Interception warnings are expected in the retry tests.

Only the reviewed copy under `artifacts/final_run/20261218T042826787463Z/` is allowed by .gitignore. Local reruns create separate timestamped folders. Run the summarizer after pytest finishes. It selects the latest top-level timestamp with a report and skips missing event files. Check that its printed path matches the pytest path before sharing. The nested review copy stays independent of local reruns.

## Reproduce in PowerShell

Use Python 3.12 and installed Google Chrome. From the project root run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:SHOP_SEED='42'
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python summarize.py
```

The tests start and stop Uvicorn on an ephemeral IPv4 loopback port. Windows must permit local sockets for asyncio and the server. No external shop or account is involved. Omit SHOP_SEED or run `Remove-Item Env:SHOP_SEED -ErrorAction SilentlyContinue` for fresh random delays. A seed is a string and resets the generator per case, so each case receives the same delay for comparison.

For machines without Chrome, run these commands before pytest

```powershell
.\.venv\Scripts\python -m playwright install chromium
$env:SHOP_BROWSER='chromium'
```

To explore manually, run the following and open http://127.0.0.1:8000/ in Chrome. Stop with Ctrl+C. The manual app has no injected faults.

```powershell
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Architecture and risks

- FastAPI serves the catalog and echoes validated updates. The mock is stateless. Each browser tab owns a single cart line in sessionStorage. Two independently fetched async ES modules mount into different sections. The listing replaces skeleton nodes with product cards. The hash-routed cart reads the shared line even if its module loaded later. This simulates independent rendering and lifecycle changes within one origin.
- tests/conftest.py owns server, browser isolation and evidence. automation/pages.py owns UI interactions. automation/routes.py delays only the fetched product response with a scheduled asyncio callback. No synchronization depends on guessing a page load duration.
- automation/observer.js installs before navigation. A MutationObserver records the busy layout with measured skeleton height, then removal. A frame poll with performance.now deadlines also wakes on recorded events. This retains short transitions. Removal time is the DOM observer callback, not a measurement of physical screen paint.
- Playwright checks actionability. Three attempts of up to 350 ms each permit recovery from intercepted or detached targets. Each constructs a new locator. Exhaustion opens the circuit for that operation. The separate 100 ms assertion always uses the original removal timestamp and both trusted clicks plus dblclick. A recovery beyond that budget fails the timing test. CPU contention can cause a genuine timing failure.
- route.fetch obtains the original PUT result. The test records the request, status and original and delivered JSON immediately before route.fulfill. The cart emits received after parsing and before validation. The test compares this independent client observation to the expected mutation. Python monotonic timestamps and browser performance times have different origins.
- Invalid server data must leave quantity, stored line and total unchanged, re-enable Update and surface a rejection. An unchanged cart alone could hide a dropped response. The observer captures DOM text, boundary presence and application events independently of the outcome. The local contract expects an inline alert, error console entry and rejection telemetry. A missing settlement times out. Uncaught exceptions and unexpected final boundaries fail the flow.

## Traceability

All test names below are in tests/test_shop.py. The unqualified test_quantity covers valid, fractional and price.

| Criterion | Implementation | Test and expected evidence |
|---|---|---|
| Independent components | app/main.py, app/static/index.html, listing.js, cart.js, style.css | test_quantity exercises both mounts |
| 1 Listing interception | automation/routes.py | test_quantity records URL, selected 3000–6000 ms delay and elapsed delay |
| 2 Ordered state transitions | automation/observer.js, automation/pages.py | test_quantity requires busy skeleton then idle cards |
| 3 Rapid first size selection | automation/pages.py, automation/observer.js | test_quantity requires trusted double-click within 100 ms |
| 3 Bounded retries | automation/pages.py | test_breaker places a real overlay and verifies three intercepted attempts |
| 4 Cart workflow | automation/pages.py, app/static/cart.js | test_quantity[valid] selects M, adds, navigates and changes 1 to 2 with total $48 |
| 5 Injection integrity | automation/routes.py, app/static/cart.js | test_quantity[fractional] delivers 1.5, test_quantity[price] delivers price 0.01 |
| 6 Reaction and silent failure | automation/observer.js, automation/pages.py, tests/conftest.py | test_quantity[fractional] and test_quantity[price] retain 1 and $24 with visible rejection. test_quantity[valid] accepts without errors |
| 3 Retry recovery | automation/pages.py | test_retry_replaces_detached_target verifies a new locator after target replacement |
| 6 Silent failure control | automation/pages.py, tests/test_shop.py | test_hidden_rejection verifies hidden feedback fails the rejection assertion |
| 7 Evidence | tests/conftest.py, summarize.py | test_quantity and test_breaker produce per-case evidence and session outcomes |

## Review evidence

Each invocation creates artifacts/<UTC timestamp>/. report.json records phase outcomes, durations, errors and exit code. Each test folder contains events.json, execution.log and final.png. Checkout cases also capture loading.png. The blocked overlay test intentionally generates Playwright timeout warnings. summarize.py merges the latest completed report and event files into summary.json, lists screenshot names and returns the pytest exit code. Keep the entire run folder together. Interrupted runs may lack a report.

Verified on installed Chrome. The retry test replaces the target after a real intercepted attempt and verifies recovery with a fresh locator. Other browsers and removal between the two physical clicks remain unverified. See [the audit](AUDIT.md) for the detailed evidence matrix. The second product supports manual exploration. Automated checkout targets the first product.
