import json
import logging
import os
import socket
import threading
from datetime import datetime, timezone
from pathlib import Path
from collections.abc import AsyncIterator, Iterator

import pytest
import uvicorn
from playwright.async_api import Page, async_playwright

from app.main import app

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "artifacts" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
RUN.mkdir(parents=True)
RESULTS: dict = {}


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    result = RESULTS.setdefault(report.nodeid, {})
    result[report.when] = {"outcome": report.outcome, "seconds": report.duration,
                           "error": report.longreprtext if report.failed else None}


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    (RUN / "report.json").write_text(json.dumps({
        "exit_code": exitstatus, "seed": os.getenv("SHOP_SEED"), "tests": RESULTS
    }, indent=2), encoding="utf-8")
    print(f"Evidence saved in {RUN}")


@pytest.fixture(scope="session")
def url() -> Iterator[str]:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen()
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", ws="none"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{sock.getsockname()[1]}"
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            assert not thread.is_alive()


@pytest.fixture
def folder(request: pytest.FixtureRequest) -> Path:
    path = RUN / request.node.name
    path.mkdir()
    RESULTS.setdefault(request.node.nodeid, {})["folder"] = path.name
    return path


@pytest.fixture
def evidence(folder: Path) -> Iterator[dict]:
    data = {"console": [], "exceptions": []}
    handler = logging.FileHandler(folder / "execution.log", encoding="utf-8")
    logging.getLogger().addHandler(handler)
    try:
        yield data
    finally:
        logging.getLogger().removeHandler(handler)
        handler.close()
        (folder / "events.json").write_text(json.dumps(data, indent=2), encoding="utf-8")


@pytest.fixture
async def page(folder: Path, evidence: dict) -> AsyncIterator[Page]:
    async with async_playwright() as driver:
        channel = os.getenv("SHOP_BROWSER", "chrome")
        browser = await driver.chromium.launch(channel=None if channel == "chromium" else channel)
        evidence["browser"] = [channel, browser.version]
        tab = await browser.new_page(service_workers="block")
        tab.set_default_timeout(4000)
        tab.on("console", lambda msg: evidence["console"].append([msg.type, msg.text]))
        tab.on("pageerror", lambda exc: evidence["exceptions"].append(str(exc)))
        await tab.add_init_script(path=ROOT / "automation/observer.js")
        try:
            yield tab
        finally:
            try:
                evidence["events"] = await tab.evaluate("window.audit || []")
                await tab.screenshot(path=folder / "final.png", full_page=True)
            finally:
                await browser.close()
