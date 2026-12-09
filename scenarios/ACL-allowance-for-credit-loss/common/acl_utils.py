# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import asyncio
from playwright.async_api import Page

from acl_config import build_cache

DEFAULT_TIMEOUT = 180000
DEFAULT_SLEEP = 5000
DEFAULT_NAVIGATION_TIMEOUT = 180000

_CACHE = None


def loc(key: str) -> str:
    """Look up a version-resolved locator string from locators.yaml."""
    global _CACHE
    if _CACHE is None:
        _CACHE = build_cache()
    if key not in _CACHE:
        raise KeyError(f"Locator key '{key}' not found")
    return _CACHE[key]


async def sleep(ms: int) -> None:
    await asyncio.sleep(ms / 1000)


async def wait_for_page_load(page: Page) -> None:
    try:
        await page.wait_for_load_state("domcontentloaded", timeout=10000)
    except Exception:
        pass
    try:
        await page.wait_for_load_state("networkidle", timeout=3000)
    except Exception:
        pass


async def login(page: Page, username: str, password: str) -> None:
    """Sign in via SASLogon if the login form is presented."""
    page.set_default_timeout(DEFAULT_TIMEOUT)
    page.set_default_navigation_timeout(DEFAULT_NAVIGATION_TIMEOUT)
    if await page.locator("#username").is_visible():
        await page.fill("#username", username)
        await page.fill("#password", password)
        await page.locator('button:has-text("Sign in")').click()
        await sleep(5000)
        try:
            admin_btn = page.locator('button#sas-admin, button:has-text("Yes")').first
            if await admin_btn.is_visible(timeout=3000):
                await admin_btn.click()
        except Exception:
            pass
        await wait_for_page_load(page)


async def scroll_page_multiple_times(page: Page, times: int) -> None:
    for _ in range(times):
        await page.evaluate("window.scrollBy(0, window.innerHeight)")
        await sleep(500)
