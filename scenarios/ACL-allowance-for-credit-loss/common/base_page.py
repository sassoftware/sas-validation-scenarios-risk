# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import logging
import re
from enum import StrEnum
from typing import List
from playwright.async_api import Locator, Page, expect

from acl_utils import DEFAULT_TIMEOUT, wait_for_page_load

logger = logging.getLogger(__name__)


class CycleTabs(StrEnum):
    """String representation of tab views in ACL."""

    REPORTS = "tabReports"
    REVIEWS = "tabReviews"
    PARAMETERS = "tabParameters"


class WorkflowStatus(StrEnum):
    """List of potential workflow statuses."""

    APPROVED = "Approved"
    CHANGES_IN_PROGRESS = "Changes in progress"
    CLOSED = "Closed"
    COMPLETE = "Complete"
    CREATED = "Created"
    IN_PROGRESS = "In progress"
    PENDING = "Pending"
    PENDING_APPROVAL = "Pending approval"
    RUNNING = "Running"
    WAITING_FOR_APPROVAL = "Waiting for approval"
    LOCKED = "Locked"


class AgGrid(StrEnum):
    """Basic AgGrid selectors."""

    COLUMN_HEADER_TEXT = ".ag-header-cell-text"
    TABLE_BODY = ".ag-body-viewport"
    TABLE_HEADER = ".ag-header"
    TABLE_LOADING_OVERLAY = ".ag-overlay-loading-center"


class Alert(StrEnum):
    """Selectors for alert toasts."""

    CLOSE = "[data-testid='errorMessageDialog-errorToast-dismissButton']"
    CONTENT = "div.p-toast-message-content"
    SUMMARY = "[data-testid='successToast']"


class Dialog(StrEnum):
    """Dialog selectors."""

    CANCEL_BTN = ".p-dialog-footer [data-testid='cancel-btn']"
    CLOSE_BTN = "button.p-dialog-header-close"
    CONTENT = ".p-dialog-content"
    LOADING = ".loading-dialog"
    OK_BTN = ".p-dialog-footer button[data-testid='ok-btn']"
    TITLE = ".p-dialog-title"


class Dropdown(StrEnum):
    """Common dropdown selectors."""

    PANEL = ".p-dropdown-panel"
    VALUE = "li[aria-label='{}']"


class Workflow:
    """Locators for workflow elements."""

    def __init__(self, page: Page):
        self.active_task = page.locator(
            "[data-testid^='Activetask'], .s-value[data-testid*='Activetask']"
        ).first
        self.btn = WorkflowButtons(page)
        self.mode = page.locator("[id*='workflow_mode_container_content'] .s-value")
        self.status = page.locator(
            "[data-testid^='Status'][data-testid$='value'], [data-testid^='Status']"
        ).first
        self.transition_ddn = page.locator(
            "[data-testid='select-workflow_transitions-dropdown'], [id*='workflow_transitions']"
        ).first


class WorkflowButtons:
    """Locators for workflow buttons."""

    def __init__(self, page: Page):
        self.go = page.locator(
            "[data-testid='primary-workflow_transitions-button'], "
            "[name^='workflow_transitions-button'], button[aria-label='Go']"
        ).first
        self.save = page.locator("[data-testid^='button-save_']").first
        self.start = page.locator("[data-testid^='button-start_workflow_']").first


class WorkflowTask(StrEnum):
    """List of potential ACL workflow active tasks."""

    ACCEPT = "Accept"
    APPROVE = "Approve"
    CLOSE = "Close"
    CREATE = "Create"
    PROCESS = "Process"
    DATA_QUALITY = "Run Data Quality"
    ATTRIBUTION_ANALYSIS = "Run Attribution Analysis"
    DISCLOSURE_REPORTS = "Generate Disclosures"
    REVIEW_DISCLOSURE = "Review Disclosure Reports"
    AUDIT_SIGN_OFF = "Generate Audit Report and Sign Off"
    SKIP = "Skip"
    EXECUTE = "Execute Script"
    CREDIT_RISK_ANALYSIS = "Run Credit Risk Analysis"
    REVIEW_CREDIT_RISK = "Review Credit Risk Results"
    SIGN_OFF = "Sign Off"
    REVIEW_DATA_QUALITY = "Review Data Quality Results"


class BasePage:
    def __init__(self, page: Page):
        self.page = page
        self.get = page.locator
        self.workflow = Workflow(page)

    async def wait_for_ready(self, timeout_ms: int = 30000):
        """Wait for page load, network idle, and loading dialogs/spinners to detach completely."""
        await wait_for_page_load(self.page)
        await self.wait_for_loading_to_clear(detach_timeout=timeout_ms)
        await self.page.wait_for_timeout(500)

    async def wait_for_loading_to_clear(
        self, container=None, appear_timeout: int = 3000, detach_timeout: int = 20000
    ):
        """Wait out a loading spinner's full appear-then-detach cycle."""
        scope = container or self.page
        loaders = scope.locator(
            ".loading-dialog, [data-testid='loading-dialog'], "
            ".ag-overlay-loading-center, .sas_components-ProgressCircle-ProgressCircle_circle"
        )
        try:
            await loaders.first.wait_for(state="visible", timeout=appear_timeout)
        except Exception:
            return
        try:
            await loaders.first.wait_for(state="detached", timeout=detach_timeout)
        except Exception:
            pass

    async def wait_and_click(self, selector: str):
        await self.page.wait_for_selector(selector)
        await self.page.click(selector)

    async def wait_and_fill(self, selector: str, text: str):
        await self.page.wait_for_selector(selector)
        await self.page.fill(selector, text)

    async def add_item_to_table(
        self, table: Locator, names: List[str], partial_match: bool = True
    ):
        """Click addItem button to open dialog and select item(s) to add to a table."""
        add_btn = table.locator(
            "span[class~='si-addItem'], [data-testid^='link-btn'], [data-testid^='addItem'], "
            "[data-testid$='add-btn'], [data-testid^='objectSelectorInput-button']"
        ).first

        for name in names:
            await add_btn.wait_for(state="visible", timeout=15000)
            await add_btn.click()

            dialog = self.page.locator("[role='dialog']").first
            await dialog.wait_for(state="visible", timeout=15000)
            await self.wait_for_loading_to_clear(
                container=dialog, appear_timeout=3000, detach_timeout=15000
            )

            search_input = dialog.locator(
                "[data-testid*='search-input-searchInput-input'], "
                "[data-testid*='search'] input, input[placeholder='Search']"
            ).first
            if await search_input.is_visible():
                await search_input.fill(name)
                search_btn = dialog.locator(
                    "[data-testid*='search-input-searchButton'], button[aria-label='Start search']"
                ).first
                if await search_btn.is_visible():
                    await search_btn.click()
                else:
                    await search_input.press("Enter")
                await self.wait_for_loading_to_clear(
                    container=dialog, appear_timeout=3000, detach_timeout=15000
                )

            if partial_match:
                name_element = dialog.locator(
                    f".ag-row:has-text('{name}'), [role='row']:has-text('{name}')"
                ).first
            else:
                name_element = dialog.locator(
                    f".ag-row [role='gridcell']:text-is('{name}')"
                ).first

            ok_btn = dialog.locator(
                "[data-testid*='firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
            ).first
            cancel_btn = dialog.locator(
                "[data-testid*='dismissButton'], [data-testid='cancel-btn'], button:has-text('Cancel')"
            ).first

            try:
                await name_element.wait_for(state="visible", timeout=10000)
                await name_element.click(force=True)
                await self.page.wait_for_timeout(500)
                await expect(ok_btn).to_be_enabled(timeout=10000)
                await ok_btn.click()
            except Exception:
                await cancel_btn.click()
            await dialog.wait_for(state="hidden", timeout=15000)

    async def check_object_status(self, status: str) -> str:
        """Return object status for assertions."""
        await expect(self.workflow.status).to_contain_text(status, timeout=DEFAULT_TIMEOUT)
        return (await self.workflow.status.text_content()) or ""

    async def check_active_task(self, task: str) -> str:
        """Return active task for assertions."""
        await expect(self.workflow.active_task).to_contain_text(task, timeout=DEFAULT_TIMEOUT)
        return (await self.workflow.active_task.text_content()) or ""

    async def start_workflow(self) -> None:
        """Click the start workflow button."""
        await self.workflow.btn.start.click()
        await expect(self.get(Dialog.LOADING)).not_to_be_visible(timeout=30000)

    def dropdown_option(self, option: str) -> Locator:
        """Return locator for dropdown value."""
        return self.get(
            f"[role='option'][aria-label='{option}'], "
            f"[role='option']:has-text('{option}'), [data-testid*='{option}']"
        )

    async def workflow_transition(self, transition: str, reason: str = None):
        """Take steps to progress to the next stage in a workflow."""
        await self.wait_for_ready()
        await expect(self.workflow.transition_ddn).to_be_visible(timeout=30000)
        await self.workflow.transition_ddn.scroll_into_view_if_needed()

        current_text = await self.workflow.transition_ddn.inner_text()
        if transition not in current_text:
            try:
                await self.workflow.transition_ddn.click(timeout=5000)
            except Exception:
                await self.dismiss_error_toast_if_present(timeout=2000)
                await self.workflow.transition_ddn.click()
            await self.page.wait_for_timeout(500)
            option_locator = self.dropdown_option(transition).first
            await option_locator.wait_for(state="visible", timeout=5000)
            await option_locator.click()
            await self.page.wait_for_timeout(500)

        go_btn = self.workflow.btn.go
        await go_btn.scroll_into_view_if_needed()
        await expect(go_btn).to_be_visible(timeout=10000)
        await expect(go_btn).to_be_enabled(timeout=15000)
        await go_btn.click()

        if reason:
            await self.workflow.change_reason.fill(reason)
            await self.get(Dialog.OK_BTN).click()
        await self.page.wait_for_timeout(2000)
        await self.wait_for_ready()
        await self.dismiss_error_toast_if_present(timeout=1500)

    async def select_dual_items(self, item_names: list[str]):
        for name in item_names:
            search_input = self.page.get_by_test_id(
                "CustomItems-dualSelector-sourceLayout-search-searchInput-input"
            )
            await search_input.wait_for(state="visible", timeout=5000)
            await search_input.fill(name)

            row = (
                self.page.get_by_test_id(
                    "CustomItems-dualSelector-sourceLayout-sourceTable-gridcell-row0-col0"
                )
                .locator("div")
                .nth(1)
            )
            await row.wait_for(state="visible", timeout=5000)
            await row.dblclick()

    async def switch_tabview(self, tab: str):
        """Switch to tabview within object."""
        tab_element = self.page.locator(
            f"[data-testid='{tab}'], [role='tab']:has-text('{tab}'), li [data-testid='{tab}']"
        ).first
        await tab_element.wait_for(state="visible", timeout=10000)
        await tab_element.click()
        await self.page.wait_for_timeout(1000)

    async def dismiss_error_toast_if_present(self, timeout: int = 2000) -> bool:
        """If errorMessageDialog-errorToast appears, click its Close button and wait for it to hide."""
        header = self.page.locator("[data-testid='errorMessageDialog-errorToast-header']:visible").first
        try:
            await header.wait_for(state="visible", timeout=timeout)
        except Exception:
            return False

        close_btn = self.page.locator(
            "[data-testid^='errorMessageDialog-errorToast'] button:has-text('Close'):visible, "
            "[data-testid^='errorMessageDialog-errorToast'] [role='button']:has-text('Close'):visible, "
            "[data-testid^='errorMessageDialog-errorToast'] button:visible"
        ).first
        if await close_btn.count():
            logger.info("Dismissing errorMessageDialog-errorToast via Close button.")
            await close_btn.click(force=True)
            try:
                await header.wait_for(state="hidden", timeout=10000)
            except Exception:
                pass
            await self.page.wait_for_timeout(500)
            return True

        logger.warning("errorMessageDialog-errorToast-header visible, but no Close button found.")
        return False

    def _report_link_locator(self, report_name: str):
        return self.page.locator(
            f"a:has-text('{report_name}'), [data-testid='link']:has-text('{report_name}'), "
            f"[role='link']:has-text('{report_name}')"
        ).first

    async def verify_report_link(self, report_name: str, timeout: int = 15000) -> None:
        """Verify that a report link is visible without opening the VA popup."""
        link_locator = self._report_link_locator(report_name)
        await expect(link_locator).to_be_visible(timeout=timeout)

    async def click_report(self, report_name: str) -> Page:
        link_locator = self._report_link_locator(report_name)
        await expect(link_locator).to_be_visible(timeout=15000)
        async with self.page.context.expect_page() as new_page_info:
            await link_locator.click()
        new_page = await new_page_info.value
        try:
            await new_page.wait_for_load_state("domcontentloaded", timeout=30000)
        except Exception:
            pass
        return new_page
