# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from playwright.async_api import Page, expect

from base_page import BasePage


class DataQualityPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)

    async def _select_modal_item(self, button_index: int, item_query: str):
        """Open object selector modal, search query, select the matching row, and click OK."""
        await self.wait_for_ready()

        param_tab = self.page.locator(
            "[data-testid='tabParameters'], [role='tab']:has-text('Parameters'), li [data-testid='tabParameters']"
        ).first
        if await param_tab.is_visible():
            await param_tab.click()
            await self.wait_for_ready()

        dq_container = self.page.locator("#DQSpreadsheet, [data-testid='DQSpreadsheet']").first
        await dq_container.wait_for(state="visible", timeout=20000)

        browse_btns = dq_container.locator(
            "[data-testid='objectSelectorInput-button'], button[aria-label='Browse']"
        )
        browse_btn = browse_btns.nth(button_index)
        await browse_btn.wait_for(state="visible", timeout=20000)
        await browse_btn.click()

        dialog = self.page.locator(
            "[data-testid*='CQFD-dialog'], [data-testid*='-dialog'], [role='dialog']"
        ).first
        await dialog.wait_for(state="visible", timeout=20000)

        await self.wait_for_loading_to_clear(
            container=dialog, appear_timeout=3000, detach_timeout=15000
        )

        if item_query:
            search_input = dialog.locator(
                "[data-testid='AgGridTableToolbar-search-input-searchInput-input'], "
                "[data-testid*='search'] input, input[placeholder='Search'], input[aria-label='Search']"
            ).first
            if await search_input.is_visible():
                await search_input.fill(item_query)
                search_btn = dialog.locator(
                    "[data-testid='AgGridTableToolbar-search-input-searchButton'], button[aria-label='Start search']"
                ).first
                if await search_btn.is_visible():
                    await search_btn.click()
                else:
                    await search_input.press("Enter")
                await self.wait_for_loading_to_clear(
                    container=dialog, appear_timeout=3000, detach_timeout=15000
                )

        target_row = dialog.locator(
            f".ag-center-cols-container .ag-row:has-text('{item_query}'), "
            f".ag-row:has-text('{item_query}'), [role='row']:has-text('{item_query}')"
        ).first
        try:
            await target_row.wait_for(state="visible", timeout=5000)
            row = target_row
        except Exception:
            row = dialog.locator(
                ".ag-center-cols-container .ag-row:not(:has-text('No items are available')), "
                ".ag-row:not(:has-text('No items are available')):not(:has-text('Rule Set ID'))"
            ).first
            await row.wait_for(state="visible", timeout=15000)

        ok_btn = dialog.locator(
            "[data-testid*='firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
        ).first

        await row.click()
        await self.page.wait_for_timeout(500)

        if not await ok_btn.is_enabled():
            first_cell = row.locator(".ag-cell, [role='gridcell']").first
            if await first_cell.is_visible():
                await first_cell.click(force=True)
                await self.page.wait_for_timeout(300)
            if not await ok_btn.is_enabled():
                await row.dblclick(force=True)
                await self.page.wait_for_timeout(300)

        await expect(ok_btn).to_be_enabled(timeout=10000)
        await ok_btn.click()
        await dialog.wait_for(state="hidden", timeout=15000)
        await self.wait_for_ready()

    async def save_parameters(self):
        """Save the configured parameters in the current task."""
        save_btn = self.page.locator(
            "[data-testid='button-save_claimed_by_me'], [data-testid^='button-save_'], button:has-text('Save')"
        ).first
        if await save_btn.is_visible():
            await save_btn.click()
            await self.page.wait_for_timeout(2000)

    async def select_dq_spreadsheet(self, dq_rule_name: str):
        await self._select_modal_item(button_index=0, item_query=dq_rule_name)

    async def select_credit_portfolio(self, port_nm: str):
        await self._select_modal_item(button_index=1, item_query=port_nm)
