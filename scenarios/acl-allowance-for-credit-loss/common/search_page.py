# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from playwright.async_api import Page, expect

from base_page import BasePage


class SearchPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.base_url = "/SASRiskCirrus/Solutions/ACL/#/Cycles"

    async def search_cycle(self, cycle_id: str):
        """Search for a specific cycle using the search textbox."""
        table = self.page.locator("[data-testid='ObjectManager-Cycle-table']")
        if not await table.is_visible():
            cycles_tab = self.page.locator(
                "[role='tab'][data-testid='/Cycles'], [data-testid='/Cycles']"
            ).first
            if await cycles_tab.is_visible():
                await cycles_tab.click()
            else:
                nav_btn = self.page.locator("#cycles, [data-testid='cycles']").first
                await nav_btn.click()

            try:
                await table.wait_for(state="visible", timeout=10000)
            except Exception:
                try:
                    await self.page.goto(
                        self.base_url, wait_until="domcontentloaded", timeout=15000
                    )
                    await table.wait_for(state="visible", timeout=10000)
                except Exception:
                    pass
            await self.wait_for_ready()

        search_input = self.page.locator(
            "[data-testid='search-input-searchInput-input'], "
            "[data-testid='search-input'] input, input[placeholder='Search'], input[aria-label='Search']"
        ).first

        if not await search_input.is_visible():
            filter_btn = self.page.locator(
                "[data-testid='filter-btn'], button[aria-label='Filter']"
            ).first
            if await filter_btn.is_visible():
                await filter_btn.click()
                await self.page.wait_for_timeout(300)

        await search_input.fill(cycle_id)

        search_btn = self.page.locator(
            "[data-testid='search-input-searchButton'], "
            "button[aria-label='Start search'], button.s-search-button"
        ).first
        if await search_btn.is_visible():
            await search_btn.click()
        else:
            await search_input.press("Enter")

        await self.page.wait_for_timeout(2000)

    async def delete_cycle(self, cycle_id: str, confirm: bool = False):
        """Delete a cycle if it exists."""
        cycle_row = self.page.locator(".ag-row[role='row']").filter(has_text=cycle_id)
        if await cycle_row.count() > 0:
            row_id = await cycle_row.first.get_attribute("row-id")
            pinned_cb = self.page.locator(
                f".ag-pinned-left-cols-container [row-id='{row_id}'] input.ag-checkbox-input, "
                f".ag-pinned-left-cols-container [row-id='{row_id}'] input[type='checkbox']"
            ).first
            if await pinned_cb.is_visible():
                await pinned_cb.click(force=True)
            else:
                await cycle_row.first.click()

            delete_btn = self.page.locator(
                "[data-testid='delete-btn'], button[aria-label='Delete']"
            ).first
            await expect(delete_btn).to_be_visible(timeout=10000)
            await expect(delete_btn).to_be_enabled(timeout=10000)
            await delete_btn.click()

            confirm_dialog_testid = (
                "[data-testid='confirm-dialog-dialog'], [data-testid='confirm-dialog-modal']"
            )
            confirm_dialog = self.page.locator(
                f"{confirm_dialog_testid}, [role='dialog']"
            ).first
            await expect(confirm_dialog).to_be_visible(timeout=10000)

            ok_btn = confirm_dialog.locator(
                "[data-testid='confirm-dialog-firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
            ).first
            await expect(ok_btn).to_be_enabled(timeout=10000)
            await ok_btn.click()
            await expect(self.page.locator(confirm_dialog_testid).first).not_to_be_visible(
                timeout=10000
            )
            await self.page.wait_for_timeout(1000)

            preview_dialog_testid = (
                "[data-testid='novaDialog-dialog'], [data-testid='delete-preview-dialog']"
            )
            preview_dialog = self.page.locator(
                f"{preview_dialog_testid}, [role='dialog']"
            ).first
            try:
                if await preview_dialog.is_visible(timeout=5000):
                    final_delete_btn = preview_dialog.locator(
                        "[data-testid='novaDialog-firstButton'], "
                        "[data-testid='delete-btn'], button:has-text('Delete')"
                    ).first
                    await expect(final_delete_btn).to_be_visible(timeout=10000)
                    await expect(final_delete_btn).to_be_enabled(timeout=10000)
                    await final_delete_btn.click()
                    await expect(
                        self.page.locator(preview_dialog_testid).first
                    ).not_to_be_visible(timeout=15000)
            except Exception:
                pass

            await self.page.wait_for_timeout(2000)

    async def verify_cycle_deleted(self, cycle_id: str):
        """Verify cycle was deleted."""
        cycle_element = self.page.locator(".ag-row[role='row']").filter(has_text=cycle_id)
        await expect(cycle_element).to_have_count(0, timeout=10000)

    async def open_cycle(self, cycle_id: str):
        await self.wait_for_ready()
        tab = self.page.locator(f"[data-testid*='/Cycle/edit/']:has-text('{cycle_id}')").first
        if await tab.is_visible():
            await tab.click()
            await self.wait_for_ready()
            return

        await self.search_cycle(cycle_id)
        cycle_link = self.page.locator(
            f".ag-row[role='row'] a:has-text('{cycle_id}'), "
            f".ag-row[role='row'] [role='gridcell']:has-text('{cycle_id}')"
        ).first
        if await cycle_link.is_visible():
            await cycle_link.dblclick()
        else:
            cycle_row = self.page.locator(".ag-row[role='row']").filter(has_text=cycle_id).first
            await cycle_row.dblclick()

        await self.wait_for_ready()
        try:
            await self.page.locator(
                "[data-testid*='/Cycle/edit/'], [data-testid^='Status']"
            ).first.wait_for(state="visible", timeout=20000)
        except Exception:
            pass
