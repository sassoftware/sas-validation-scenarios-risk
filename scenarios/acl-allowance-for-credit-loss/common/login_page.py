# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from playwright.async_api import Page

from acl_utils import login
from base_page import BasePage


class LoginPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self._base_url = "/SASRiskCirrus/Solutions/ACL/#/Cycles"

    async def login(self, username: str, password: str):
        """Login to ACL application and ensure navigation to Cycles page."""
        try:
            await self.page.goto(self._base_url, wait_until="domcontentloaded", timeout=15000)
        except Exception:
            pass
        await login(self.page, username, password)

        table = self.page.locator("[data-testid='ObjectManager-Cycle-table']")
        if not await table.is_visible():
            await self.page.evaluate(
                """() => {
                    const el = document.querySelector('#cycles') || document.querySelector('[data-testid="cycles"]');
                    if (el) el.click();
                }"""
            )
            cycles_tab = self.page.locator(
                "[role='tab'][data-testid='/Cycles'], [data-testid='/Cycles']"
            ).first
            if await cycles_tab.is_visible():
                await cycles_tab.click(force=True)
            try:
                await table.wait_for(state="visible", timeout=10000)
            except Exception:
                try:
                    await self.page.goto(
                        self._base_url, wait_until="domcontentloaded", timeout=15000
                    )
                    await table.wait_for(state="visible", timeout=10000)
                except Exception:
                    pass
