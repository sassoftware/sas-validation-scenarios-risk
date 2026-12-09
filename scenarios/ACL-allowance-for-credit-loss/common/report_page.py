# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from playwright.async_api import Page, expect

from base_page import BasePage


class ReportGenerationPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)

    async def select_report_items(self, report_names: list[str]):
        """Select disclosure reports from dual selector if present."""
        await self.wait_for_ready()
        dual_selector = self.page.locator("[data-testid='CustomItems-dualSelector']").first
        if await dual_selector.is_visible():
            await self.select_dual_items(report_names)

    async def select_analysis_data(self, data_name: str):
        """Assign financing receivables data if table is present."""
        frhtm = self.page.locator(
            "[data-testid='FRHTM'], #FRHTM, [data-testid='CirrusObjectsObjectTableToolbar-FRHTM']"
        ).first
        if await frhtm.is_visible():
            await self.add_item_to_table(frhtm, [data_name])

    async def download_reports(self):
        """Select all generated report attachments and download them."""
        container = self.page.locator("[data-testid='report_attachments']").first
        if not await container.is_visible():
            return

        row_checkboxes = container.locator(
            ".ag-row input[type='checkbox'], [role='row'] input[type='checkbox']"
        )
        try:
            await row_checkboxes.first.wait_for(state="visible", timeout=10000)
        except Exception:
            return

        count = await row_checkboxes.count()
        for i in range(count):
            cb = row_checkboxes.nth(i)
            if not await cb.is_checked():
                await cb.click()
                await self.page.wait_for_timeout(200)

        attach_down = container.locator(
            "[data-testid='downloadAttachment-btn'], [data-testid='button-attachmentDownload'], "
            "#attachmentDownload, button[aria-label*='Download'], button:has-text('Download')"
        ).first
        if await attach_down.is_visible():
            await expect(attach_down).to_be_enabled(timeout=10000)
            await attach_down.click()
            await self.page.wait_for_timeout(2000)
