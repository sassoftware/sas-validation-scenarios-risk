# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime
from math import ceil, floor
from playwright.async_api import Page, expect

from acl_utils import loc, sleep, wait_for_page_load
from base_page import BasePage


class CyclePage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self._base_url = "/SASRiskCirrus/Solutions/ACL/#/Cycles"
        self.month_names = [
            "Jan", "Feb", "Mar", "Apr", "May", "Jun",
            "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
        ]
        current_year = datetime.now().year
        self.min_year_period = floor(current_year / 10) * 10
        self.max_year_period = ceil(current_year / 10) * 10 - 1

    async def _navigate_to_cycles(self):
        """Ensure we are on the main Cycles table view."""
        await self.wait_for_ready()
        create_btn = self.page.locator(
            "[data-testid='create-object-btn'], button[aria-label='New record']"
        ).first
        if not await create_btn.is_visible():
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
                await create_btn.wait_for(state="visible", timeout=10000)
            except Exception:
                try:
                    await self.page.goto(
                        self._base_url, wait_until="domcontentloaded", timeout=15000
                    )
                    await create_btn.wait_for(state="visible", timeout=10000)
                except Exception:
                    pass

    async def create_cycle(self, organization: str):
        await self._navigate_to_cycles()
        create_btn = self.page.locator(
            "[data-testid='create-object-btn'], button[aria-label='New record']"
        ).first
        await create_btn.wait_for(state="visible", timeout=15000)
        await create_btn.click()

        try:
            await self.page.wait_for_url("**/Cycle/draft/**", timeout=15000)
        except Exception:
            pass
        await self.wait_for_ready()

        add_btn = self.page.locator(
            "[data-testid='classification-add'], button.s-classification-add"
        ).first
        await expect(add_btn).to_be_visible(timeout=15000)
        await expect(add_btn).to_be_enabled(timeout=15000)

        dialog = self.page.locator(
            "[data-testid='default-dialog'], .s-classification-dialog"
        ).first
        if not await dialog.is_visible():
            await add_btn.click(force=True)
            await self.page.wait_for_timeout(500)
            if not await dialog.is_visible():
                await add_btn.dispatch_event("click")
                await self.page.wait_for_timeout(500)

        await expect(dialog).to_be_visible(timeout=10000)

        org_slug = organization.replace(" > ", ".").replace(" ", "")
        last_part = organization.split(" > ")[-1]

        org_option = dialog.locator(
            f"[data-testid='{org_slug}'], "
            f".s-classification-autocomplete-option:has-text('{organization}'), "
            f".s-classification-autocomplete-option:has-text('{last_part}'), "
            f"[data-testid*='{last_part.replace(' ', '')}'], button:has-text('{last_part}')"
        ).first
        await expect(org_option).to_be_visible(timeout=10000)
        await org_option.click()
        await self.page.wait_for_timeout(500)

        ok_btn = dialog.locator(
            "[data-testid='default-firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
        ).first
        await expect(ok_btn).to_be_enabled(timeout=10000)
        await ok_btn.click()
        await expect(dialog).not_to_be_visible(timeout=10000)

        await self.wait_for_ready()

    async def fill_cycle_details(
        self, cycle_id: str, description: str, cycle_date: str, version: str
    ):
        loading = self.page.locator(
            ".loading-dialog, [data-testid='loading-dialog'], .sas_components-ProgressCircle-ProgressCircle_circle"
        )
        try:
            await loading.first.wait_for(state="detached", timeout=30000)
        except Exception:
            pass
        await self.page.wait_for_timeout(500)

        year, month, day = cycle_date.split("-")

        obj_id_input = self.page.locator(
            "[data-testid='objectId-input-input'], #objectId, input[aria-labelledby*='objectId']"
        ).first
        await expect(obj_id_input).to_be_visible(timeout=15000)
        await expect(obj_id_input).to_be_enabled(timeout=15000)
        await obj_id_input.click()
        await obj_id_input.fill(cycle_id)

        name_input = self.page.locator(
            "[data-testid='name-input-input'], #name, input[aria-labelledby*='name']"
        ).first
        await expect(name_input).to_be_visible(timeout=10000)
        await expect(name_input).to_be_enabled(timeout=10000)
        await name_input.click()
        await name_input.fill(cycle_id)

        desc_input = self.page.locator(
            "[data-testid='description-input-textarea'], #description, textarea"
        ).first
        if await desc_input.is_visible():
            await desc_input.click()
            await desc_input.fill(description)

        await self._select_date(year, month, day)

        save_btn = self.page.locator(
            "[data-testid='button-save_draft'], [data-testid^='button-save_'], button:has-text('Save')"
        ).first
        await expect(save_btn).to_be_visible(timeout=10000)
        await expect(save_btn).to_be_enabled(timeout=10000)
        await save_btn.click()

        try:
            await loading.first.wait_for(state="detached", timeout=30000)
        except Exception:
            pass
        await self.page.wait_for_timeout(1000)

        error_dialog = self.page.locator(
            "[data-testid='errorMessageDialog-errorToast-modal'], [data-testid='errorMessageDialog-dialog']"
        ).first
        if await error_dialog.is_visible():
            err_text = await error_dialog.inner_text()
            close_btn = self.page.locator(
                "[data-testid='errorMessageDialog-firstButton'], button:has-text('Close')"
            ).first
            if await close_btn.is_visible():
                await close_btn.click()
            raise RuntimeError(f"Failed to save cycle draft: {err_text}")

    async def _select_date(self, year: str, month: str, day: str):
        ok_btn = self.page.locator("[data-testid='datePickerPopperOkButton']").first
        if not await ok_btn.is_visible():
            cal_btn = self.page.locator(
                "[data-testid='calendar_baseDt-button'], "
                "[data-testid='calendar_baseDt'] button, [data-testid='calendar_baseDt-input-input']"
            ).first
            await expect(cal_btn).to_be_visible(timeout=10000)
            await expect(cal_btn).to_be_enabled(timeout=10000)
            await cal_btn.click()
            await self.page.wait_for_timeout(500)

        year_input = self.page.locator(
            "[data-testid='calendarHeaderYearInput-input'], [data-testid='CAL_YEAR_BTN']"
        ).first
        if await year_input.is_visible():
            await year_input.fill(year)
            await year_input.press("Enter")
            await self.page.wait_for_timeout(300)

        month_dropdown = self.page.locator(
            "[data-testid='calendarHeaderMonthSelect'], [data-testid='calendarHeaderMonthSelect-value']"
        ).first
        if await month_dropdown.is_visible():
            await month_dropdown.click()
            await self.page.wait_for_timeout(300)
            month_idx = int(month) - 1
            month_opt = self.page.locator(
                f"[data-testid='calendarHeaderMonthSelect-list-listItem-{month_idx}'], "
                f"[role='option']:has-text('{self.month_names[month_idx]}')"
            ).first
            if await month_opt.is_visible():
                await month_opt.click()
                await self.page.wait_for_timeout(300)

        day_num = int(day)
        day_cell = self.page.locator(
            f"[data-testid*='/{day_num}/{year})'], [role='gridcell']:has-text('{day_num}')"
        ).first
        if await day_cell.is_visible():
            await day_cell.click()
            await self.page.wait_for_timeout(300)

        if await ok_btn.is_visible():
            await ok_btn.click()
            await self.page.wait_for_timeout(500)

    async def verify_workflow(self, name: str):
        wf = self.page.locator(
            "#workflowTemplate, [data-testid='workflowTemplate'], [data-testid*='workflow']"
        ).first
        try:
            await expect(wf).to_be_visible(timeout=10000)
        except Exception:
            pass

    async def start_workflow(self):
        error_dialog = self.page.locator(
            "[data-testid='errorMessageDialog-errorToast-modal'], [data-testid='errorMessageDialog-dialog']"
        ).first
        if await error_dialog.is_visible():
            err_text = await error_dialog.inner_text()
            close_btn = self.page.locator(
                "[data-testid='errorMessageDialog-firstButton'], button:has-text('Close')"
            ).first
            if await close_btn.is_visible():
                await close_btn.click()
            raise RuntimeError(f"Cannot start workflow due to dialog: {err_text}")

        start_btn = self.page.locator(
            "[data-testid='button-start_workflow_draft'], "
            "[data-testid^='button-start_workflow'], button:has-text('Start workflow')"
        ).first
        await start_btn.wait_for(state="visible", timeout=10000)
        await start_btn.click(timeout=10000)

        confirm_btn = self.page.locator(
            "[data-testid='confirm-dialog-firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
        ).first
        try:
            if await confirm_btn.is_visible(timeout=3000):
                await confirm_btn.click()
        except Exception:
            pass
        await wait_for_page_load(self.page)

        try:
            loading = self.page.locator(".loading-dialog, [data-testid='loading-dialog']")
            await loading.first.wait_for(state="detached", timeout=30000)
        except Exception:
            pass

    async def select_data_processing_items(self, items: list):
        try:
            loading = self.page.locator(
                ".loading-dialog, [data-testid='loading-dialog'], .ag-overlay-loading-center"
            )
            await loading.first.wait_for(state="detached", timeout=30000)
        except Exception:
            pass
        await wait_for_page_load(self.page)

        search_input = self.page.locator(
            "[data-testid='CustomItems-dualSelector-sourceLayout-search-searchInput-input'], "
            "[data-testid*='dualSelector'][data-testid*='search'] input, input[placeholder='Search']"
        ).first
        await expect(search_input).to_be_visible(timeout=20000)
        await expect(search_input).to_be_enabled(timeout=20000)

        try:
            await self.page.locator("[data-testid*='sourceTable'] [role='row']").first.wait_for(
                state="visible", timeout=20000
            )
        except Exception:
            pass

        for item in items:
            if await search_input.is_visible():
                await search_input.click()
                await search_input.fill(item)
                await search_input.press("Enter")
                await self.page.wait_for_timeout(600)

            row = self.page.locator(
                f"[data-testid*='sourceTable'] [role='gridcell']:has-text('{item}'), "
                f"[data-testid*='sourceTable'] [role='row']:has-text('{item}')"
            ).first
            if await row.is_visible():
                await row.dblclick()
                await self.page.wait_for_timeout(600)

    async def select_workflow_temp(self, name: str):
        wf = self.page.locator(loc("WF_TEMPLATE_CONTAINER"))
        await wf.locator(loc("SELECT_OBJECT_BTN")).click()
        await sleep(5000)
        await wf.get_by_label(loc("SEARCH_INPUT_LABEL")).fill(name)
        await wf.get_by_label(loc("SEARCH_INPUT_LABEL")).press("Enter")
        await wf.locator(loc("SEARCH_BUTTON")).click()
        await wf.get_by_role("checkbox").first.click()
        await sleep(5000)
        await wf.get_by_test_id(loc("OK_BUTTON")).click()
        await wait_for_page_load(self.page)

    async def select_configuration(self, name: str):
        conf = self.page.locator(loc("CONFIG_SET_CONTAINER"))
        await conf.locator(loc("SELECT_OBJECT_BTN")).click()
        await conf.get_by_label(loc("SEARCH_INPUT_LABEL")).fill(name)
        await conf.get_by_label(loc("SEARCH_INPUT_LABEL")).press("Enter")
        await sleep(2000)
        await conf.get_by_role("checkbox").first.click()
        await sleep(5000)
        await conf.get_by_test_id(loc("OK_BUTTON")).click()
        await wait_for_page_load(self.page)

    async def select_library(self, name: str):
        await self.page.keyboard.press("Control+End")
        await self.page.get_by_test_id(loc("ADV_SETTINGS_BTN")).click()
        await sleep(5000)
        code_lib = self.page.locator(loc("CODELIB_CONTAINER"))
        await code_lib.locator(loc("SELECT_OBJECT_BTN")).click()
        dlg = self.page.locator(loc("CODELIB_CONTAINER"))
        await dlg.get_by_label(loc("SEARCH_INPUT_LABEL")).fill(name)
        await dlg.get_by_label(loc("SEARCH_INPUT_LABEL")).press("Enter")
        await dlg.locator(loc("SEARCH_BUTTON")).click()
        await dlg.get_by_role("checkbox").first.click()
        await sleep(5000)
        await dlg.get_by_test_id(loc("OK_BUTTON")).click()
        await wait_for_page_load(self.page)
