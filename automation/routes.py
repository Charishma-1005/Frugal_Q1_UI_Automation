import asyncio
import logging
import os
import random
import time

from playwright.async_api import Page, Route


async def intercept(page: Page, case: str, evidence: dict) -> None:
    async def products(route: Route) -> None:
        delay = random.Random(os.getenv("SHOP_SEED")).randint(3000, 6000)
        info = evidence["listing"] = {"url": route.request.url, "delay_ms": delay}
        logging.info("Listing %s", info)
        response = await route.fetch()
        start = time.perf_counter()
        # A scheduled network fault, independent of UI synchronization.
        loop = asyncio.get_running_loop()
        deadline = start + delay / 1000
        while (remaining := deadline - time.perf_counter()) > 0:
            gate = loop.create_future()
            handle = loop.call_later(remaining, gate.set_result, None)
            try:
                await gate
            finally:
                handle.cancel()
        info["elapsed_ms"] = (time.perf_counter() - start) * 1000
        await route.fulfill(response=response)

    async def update(route: Route) -> None:
        response = await route.fetch()
        original = await response.json()
        changes = {"valid": {}, "fractional": {"quantity": 1.5}, "price": {"price": "0.01"}}
        delivered = {**original, **changes[case]}
        evidence["update"] = {
            "url": route.request.url, "method": route.request.method,
            "request": route.request.post_data_json, "status": response.status,
            "original": original, "delivered": delivered,
            "point": "automation/routes.py update -> route.fulfill(json=delivered)",
            "before_fulfill_ns": time.monotonic_ns(),
        }
        logging.info("Cart interception %s", evidence["update"])
        await route.fulfill(response=response, json=delivered)
        evidence["update"]["fulfilled"] = True

    await page.route("**/api/products", products)
    await page.route("**/api/cart/1", update)
