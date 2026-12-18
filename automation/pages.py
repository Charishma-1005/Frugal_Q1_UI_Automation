import logging
from pathlib import Path

from playwright.async_api import Error, Page, TimeoutError


class CircuitOpen(RuntimeError):
    pass


class Listing:
    def __init__(self, page: Page, evidence: dict):
        self.page = page
        self.evidence = evidence

    async def double_click(self) -> None:
        failures = self.evidence["failures"] = []
        for attempt in range(3):
            try:
                selector = self.page.locator("article").first.locator(".size")
                await selector.dblclick(timeout=350)
                return
            except Error as exc:
                if not isinstance(exc, TimeoutError) and not any(
                    token in str(exc).lower() for token in ("detached", "not attached", "intercepts pointer")
                ):
                    raise
                failures.append(str(exc))
                logging.warning("Attempt %d failed %s", attempt + 1, exc)
        raise CircuitOpen("Size selector unavailable after three attempts")

    async def buy(self, url: str, folder: Path) -> None:
        await self.page.goto(url, wait_until="domcontentloaded")
        await self.page.evaluate("untilEvent('loading', 3000)")
        await self.page.screenshot(path=folder / "loading.png")
        gone = await self.page.evaluate("untilEvent('gone', 9000)")
        await self.double_click()
        events = await self.page.evaluate("audit.filter(e => ['pointerdown','click','dblclick'].includes(e.kind))")
        self.evidence["initiation_ms"] = events[0]["ms"] - gone["ms"] if events else None
        self.evidence["double_click_ms"] = events[-1]["ms"] - gone["ms"] if events else None
        assert gone["data"] == {"busy": "false", "ready": True}
        assert [e["kind"] for e in events] == ["pointerdown", "click", "pointerdown", "click", "dblclick"]
        assert all(e["data"] and 0 <= e["ms"] - gone["ms"] <= 100 for e in events)
        card = self.page.locator("article").first
        await card.get_by_text("M", exact=True).click()
        await card.get_by_text("Add to cart").click()
        await self.page.get_by_role("link", name="Cart").click()


class Cart:
    def __init__(self, page: Page):
        self.page = page

    async def snapshot(self) -> dict:
        return await self.page.evaluate("""() => ({
            line: JSON.parse(sessionStorage.line),
            quantity: document.querySelector('#cart input').valueAsNumber,
            total: document.querySelector('#total').innerText,
            alert: document.querySelector('[role=alert]').innerText,
            status: document.querySelector('[role=status]').innerText,
            boundary: !!document.querySelector('[data-error-boundary]'),
            enabled: !document.querySelector('#cart button').disabled
        })""")

    async def update(self, evidence: dict) -> None:
        await self.page.get_by_text("Coastal tee / M").wait_for(state="attached")
        evidence["before"] = await self.snapshot()
        evidence["cart_url"] = self.page.url
        assert self.page.url.endswith("/#cart")
        assert await self.page.locator("#cart").is_visible()
        assert await self.page.locator("#listing").is_hidden()
        await self.page.get_by_label("Quantity").fill("2")
        async with self.page.expect_response("**/api/cart/1") as pending:
            await self.page.get_by_role("button", name="Update").click()
        evidence["browser_response"] = await (await pending.value).json()
        await self.page.evaluate("untilEvent('settled', 3000)")
        evidence["after"] = await self.snapshot()
        evidence["alert_visible"] = await self.page.locator("[role=alert]").evaluate(
            "el => el.checkVisibility({opacityProperty:true, visibilityProperty:true}) && el.offsetHeight > 0"
        )
