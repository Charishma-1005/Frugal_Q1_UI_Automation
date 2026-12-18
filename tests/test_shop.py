from pathlib import Path

import pytest
from playwright.async_api import Locator, Page

from automation.pages import Cart, CircuitOpen, Listing
from automation.routes import intercept


@pytest.mark.parametrize("case", ["valid", "fractional", "price"])
async def test_quantity(page: Page, url: str, folder: Path, evidence: dict, case: str) -> None:
    await intercept(page, case, evidence)
    await Listing(page, evidence).buy(url, folder)
    assert 3000 <= evidence["listing"]["delay_ms"] <= 6000
    listing = evidence["listing"]
    assert listing["url"] == url + "/api/products"
    assert listing["elapsed_ms"] >= listing["delay_ms"]
    await Cart(page).update(evidence)
    assert evidence["cart_url"] == url + "/#cart"
    wire = evidence["update"]
    assert wire["fulfilled"] and wire["method"] == "PUT" and wire["status"] == 200
    assert wire["request"] == {"quantity": 2}
    product = {"id": 1, "name": "Coastal tee", "price": "24.00"}
    assert wire["original"] == {**product, "quantity": 2}
    expected = wire["original"].copy()
    if case == "fractional":
        expected["quantity"] = 1.5
    elif case == "price":
        expected["price"] = "0.01"
    events = await page.evaluate("audit")
    lifecycle = [e for e in events if e["kind"] in {"busy", "loading", "gone"}]
    assert [e["kind"] for e in lifecycle] == ["busy", "loading", "busy", "gone"]
    assert lifecycle[0]["data"] == {"from": "false", "to": "true"}
    assert lifecycle[1]["data"] == {"busy": "true", "skeletons": 2}
    assert lifecycle[2]["data"] == {"from": "true", "to": "false"}
    assert lifecycle[3]["ms"] > lifecycle[1]["ms"]
    assert evidence["browser_response"] == expected
    assert wire["url"] == url + "/api/cart/1"
    assert [e["data"] for e in events if e["kind"] == "received"] == [expected] == [wire["delivered"]]
    before, after = evidence["before"], evidence["after"]
    assert before["line"] == {**product, "quantity": 1, "size": "M"}
    assert before["total"] == "Total $24.00" and before["quantity"] == 1
    assert not evidence["exceptions"] and not after["boundary"] and after["enabled"]
    errors = [msg for level, msg in evidence["console"] if level == "error"]
    outcomes = [e["kind"] for e in events if e["kind"] in ("accepted", "rejected")]
    dom = [e["data"] for e in events if e["kind"] == "dom"]
    assert any("Updating" in state["text"] for state in dom)
    assert not any(state["boundary"] for state in dom)
    assert [e["data"] for e in events if e["kind"] == "settled"] == [after["line"]]
    if case == "valid":
        assert outcomes == ["accepted"] and not errors
        assert after == {**before, "line": {**before["line"], "quantity": 2},
                         "quantity": 2, "total": "Total $48.00", "status": "Updated"}
    else:
        assert_feedback(evidence)
        assert after["alert"] in dom[-1]["text"]
        assert after == {**before, "alert": "Update rejected. Previous quantity retained."}
        assert outcomes == ["rejected"] and errors == ["Invalid cart response"]


async def test_breaker(page: Page, evidence: dict) -> None:
    await page.set_content('<article><button class="size">Size</button></article>'
                           '<div style="position:fixed;inset:0;background:#ddd">Blocked</div>')
    with pytest.raises(CircuitOpen):
        await Listing(page, evidence).double_click()
    assert len(evidence["failures"]) == 3
    assert all("intercepts pointer" in error for error in evidence["failures"])


def assert_feedback(evidence: dict) -> None:
    state = evidence["after"]
    assert state["boundary"] or (state["alert"].strip() and evidence["alert_visible"]), (
        "Silent failure: no user-facing rejection"
    )


async def test_hidden_rejection(page: Page, url: str, evidence: dict) -> None:
    await intercept(page, "fractional", evidence)
    await page.goto(url)
    await page.evaluate("untilEvent('gone', 9000)")
    await page.evaluate("""() => {
        sessionStorage.line = JSON.stringify({id:1, name:"Coastal tee", size:"M",
                                              quantity:1, price:"24.00"});
        location.hash = "cart";
    }""")
    await page.add_style_tag(content="[role=alert] { display:none !important }")
    await Cart(page).update(evidence)
    assert evidence["browser_response"]["quantity"] == 1.5
    assert evidence["after"]["alert"] and not evidence["alert_visible"]
    with pytest.raises(AssertionError, match="Silent failure"):
        assert_feedback(evidence)


async def test_retry_replaces_detached_target(
    page: Page, evidence: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    await page.goto("data:text/html,<article><button class=size>Old</button></article>"
                    "<div style='position:fixed;inset:0'>Blocked</div>")
    original = Locator.dblclick
    attempts: list[Locator] = []

    async def replace_on_failure(locator: Locator, **kwargs) -> None:
        attempts.append(locator)
        try:
            await original(locator, **kwargs)
        finally:
            if len(attempts) == 1:
                await page.evaluate("""() => {
                    const old = document.querySelector("button");
                    const fresh = old.cloneNode();
                    fresh.textContent = "New";
                    fresh.ondblclick = e => fresh.textContent = e.isTrusted ? "Recovered" : "Synthetic";
                    old.replaceWith(fresh);
                    document.querySelector("div").remove();
                    window.detached = !old.isConnected;
                }""")

    monkeypatch.setattr(Locator, "dblclick", replace_on_failure)
    await Listing(page, evidence).double_click()
    assert len(attempts) == 2 and attempts[0] is not attempts[1]
    assert "intercepts pointer" in evidence["failures"][0]
    evidence["detached"] = await page.evaluate("window.detached")
    assert evidence["detached"] and await page.locator("button").inner_text() == "Recovered"
