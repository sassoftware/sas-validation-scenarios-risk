# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import logging
import re

from playwright.async_api import Page

from acl_utils import loc
from base_page import BasePage

logger = logging.getLogger(__name__)


class CreditRiskAnalysisPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)
        self.LOG_LEVEL = loc("CRA_LOG_LEVEL")

    async def select_execution_table(self, table_nm: str, model_nm: str = None):
        """Select portfolio analysis data (and optionally model) in the Multi-model Orchestration table."""
        await self.wait_for_ready()

        param_tab = self.page.locator(
            "[data-testid='tabParameters'], [role='tab']:has-text('Parameters'), li [data-testid='tabParameters']"
        ).first
        if await param_tab.is_visible():
            await param_tab.click()
            await self.wait_for_ready()

        port_browse_btn = self.page.locator(
            "[col-id='portfolio'] [data-testid='objectSelectorInput-button'], "
            "[id^='cell-portfolio'] [data-testid='objectSelectorInput-button'], "
            "[data-testid='executionTable-selector'] [data-testid='objectSelectorInput-button'], "
            "[data-testid='executionTable-selector'] button[aria-label='Browse']"
        ).first

        if not await port_browse_btn.is_visible():
            add_row_btn = self.page.locator(
                "[data-testid='spreadsheet-toolbar'] [data-testid='add-btn'], "
                "[data-testid='AgGridTableToolbar-executionTable-toolbar'] [data-testid='add-btn'], "
                "[data-testid*='executionTable'] [data-testid='add-btn']"
            ).first
            await add_row_btn.wait_for(state="visible", timeout=15000)
            await add_row_btn.click()
            await self.page.wait_for_timeout(1000)

        await port_browse_btn.wait_for(state="visible", timeout=15000)
        await port_browse_btn.click()
        await self.page.wait_for_timeout(500)

        dialog = self.page.locator(
            "[data-testid*='executionTable-CQFD-dialog'], [data-testid*='CQFD-dialog'], [role='dialog']"
        ).first
        await dialog.wait_for(state="visible", timeout=15000)
        await self.wait_for_loading_to_clear(
            container=dialog, appear_timeout=3000, detach_timeout=15000
        )

        search_input = dialog.locator(
            "[data-testid*='AgGridTableToolbar-search-input-searchInput-input'], "
            "[data-testid*='search-input-searchInput-input'], [data-testid*='search'] input, input[placeholder='Search']"
        ).first
        if await search_input.is_visible():
            await search_input.fill(table_nm)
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

        row = dialog.locator(
            f".ag-row:has-text('{table_nm}'), [role='row']:has-text('{table_nm}'), "
            f"[role='gridcell']:has-text('{table_nm}'), .ag-row"
        ).first
        await row.wait_for(state="visible", timeout=10000)
        await row.click()
        await self.page.wait_for_timeout(500)

        ok_btn = dialog.locator(
            "[data-testid='executionTable-CQFD-firstButton'], "
            "[data-testid*='firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
        ).first
        await ok_btn.click()
        await dialog.wait_for(state="hidden", timeout=15000)
        await self.page.wait_for_timeout(1000)

        if model_nm:
            await self.select_model(model_nm)

    async def _is_selector_already_set(
        self, container, target_name: str, field_label: str, any_non_empty: bool = False
    ) -> bool:
        """Return True if target_name (or any value when any_non_empty=True) is already selected."""
        input_values = []
        for inp in await container.locator("input").all():
            val = (await inp.input_value()).strip()
            if val:
                input_values.append(val)

        if any_non_empty and input_values:
            logger.info(f"{field_label} already has value '{input_values[0]}'; skipping browse.")
            return True

        candidates = list(input_values)
        for text in [
            (await container.inner_text()).strip(),
            ((await container.text_content()) or "").strip(),
        ]:
            if text:
                candidates.append(text)

        norm_target = re.sub(r"[\s_-]+", "", target_name).lower()
        for cand in candidates:
            if norm_target in re.sub(r"[\s_-]+", "", cand).lower():
                logger.info(f"{field_label} '{target_name}' already selected ('{cand}'); skipping browse.")
                return True

        browse_btn = container.locator("[data-testid='objectSelectorInput-button']").first
        if await browse_btn.count() and not await browse_btn.is_enabled():
            logger.info(f"{field_label} browse button disabled for '{target_name}'; skipping browse.")
            return True

        logger.info(f"{field_label} '{target_name}' not found in {candidates}; opening browse dialog.")
        return False

    async def select_model(self, model_nm: str):
        """Select model in the Multi-model Orchestration table if not already selected."""
        model_container = self.page.locator(
            "[role='gridcell'][col-id='model']:has([data-testid='objectSelectorInput-button']), "
            ".ag-cell[col-id='model']:has([data-testid='objectSelectorInput-button']), "
            "[id^='cell-model']:has([data-testid='objectSelectorInput-button']), "
            "[data-testid='executionTable-model-selector']"
        ).first
        await model_container.wait_for(state="visible", timeout=15000)

        if await self._is_selector_already_set(model_container, model_nm, "Model"):
            return

        model_browse_btn = model_container.locator("[data-testid='objectSelectorInput-button']").first
        await model_browse_btn.wait_for(state="visible", timeout=15000)
        await model_browse_btn.click()
        await self.page.wait_for_timeout(500)

        dialog = self.page.locator(
            "[data-testid*='executionTable-CQFD-dialog'], [data-testid*='CQFD-dialog'], [role='dialog']"
        ).first
        await dialog.wait_for(state="visible", timeout=15000)
        await self.wait_for_loading_to_clear(
            container=dialog, appear_timeout=3000, detach_timeout=15000
        )

        search_input = dialog.locator(
            "[data-testid*='AgGridTableToolbar-search-input-searchInput-input'], "
            "[data-testid*='search-input-searchInput-input'], [data-testid*='search'] input, input[placeholder='Search']"
        ).first
        if await search_input.is_visible():
            await search_input.fill(model_nm)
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

        row = dialog.locator(
            f".ag-row:has-text('{model_nm}'), [role='row']:has-text('{model_nm}'), "
            f"[role='gridcell']:has-text('{model_nm}'), :text('{model_nm}'), .ag-row"
        ).first
        await row.wait_for(state="visible", timeout=10000)
        await row.click()
        await self.page.wait_for_timeout(500)

        ok_btn = dialog.locator(
            "[data-testid='executionTable-CQFD-firstButton'], "
            "[data-testid*='firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
        ).first
        await ok_btn.click()
        await dialog.wait_for(state="hidden", timeout=15000)
        await self.page.wait_for_timeout(1000)

    async def _ensure_credit_risk_detail_expanded(self):
        """Ensure Credit Risk Detail accordion in Multi-model Configuration is expanded."""
        cr_section = self.page.locator(
            "[data-testid*='multimodel-AccordionEBPWithObjectSelector-WindowShade-section-0'], "
            "[class*='WindowShade_section']:has-text('Credit Risk Detail')"
        ).first
        curves_selector = cr_section.locator(
            f"[data-testid='{loc('CRA_CURVES_SELECTOR')}'], [data-testid='curves-selector']"
        ).first
        if not await curves_selector.is_visible():
            cr_header = self.page.locator(
                "[data-testid*='multimodel-AccordionEBPWithObjectSelector-WindowShade-section-0-header'], "
                "[role='button']:has-text('Credit Risk Detail')"
            ).first
            if await cr_header.is_visible():
                await cr_header.click()
                await self.page.wait_for_timeout(1000)

    async def select_curve(self, curve: str):
        """Select loss curve in the Multi-model Configuration section."""
        await self._ensure_credit_risk_detail_expanded()

        cr_section = self.page.locator(
            "[data-testid*='multimodel-AccordionEBPWithObjectSelector-WindowShade-section-0'], "
            "[class*='WindowShade_section']:has-text('Credit Risk Detail')"
        ).first
        curves_selector = cr_section.locator(
            f"[data-testid='{loc('CRA_CURVES_SELECTOR')}'], [data-testid='curves-selector']"
        ).first
        await curves_selector.wait_for(state="visible", timeout=15000)

        if await self._is_selector_already_set(curves_selector, curve, "Curve"):
            return

        loss_curve_btn = curves_selector.locator("[data-testid='objectSelectorInput-button']").first
        await loss_curve_btn.wait_for(state="visible", timeout=15000)
        await loss_curve_btn.click()
        await self.page.wait_for_timeout(1000)

        dialog = self.page.locator(
            "[data-testid*='curves-CQFD-dialog'], [data-testid*='CQFD-dialog'], [role='dialog']"
        ).first
        await dialog.wait_for(state="visible", timeout=15000)
        await self.wait_for_loading_to_clear(
            container=dialog, appear_timeout=3000, detach_timeout=15000
        )

        search_input = dialog.locator(
            "[data-testid*='AgGridTableToolbar-curves-toolbar'] [data-testid*='search-input-searchInput-input'], "
            "[data-testid*='search-input-searchInput-input'], [data-testid*='search'] input, input[placeholder='Search']"
        ).first
        if await search_input.is_visible():
            await search_input.fill(curve)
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

        row = dialog.locator(
            f".ag-row:has-text('{curve}'), [role='row']:has-text('{curve}'), .ag-row"
        ).first
        await row.wait_for(state="visible", timeout=10000)
        await row.click()
        await self.page.wait_for_timeout(500)

        ok_btn = dialog.locator(
            "[data-testid='curves-CQFD-firstButton'], "
            "[data-testid*='firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
        ).first
        await ok_btn.click()
        await dialog.wait_for(state="hidden", timeout=15000)
        await self.page.wait_for_timeout(1000)

    async def select_stage_allocation_rule(self, rule_name: str):
        """Select stage allocation rule in the Multi-model Configuration section."""
        await self._ensure_credit_risk_detail_expanded()

        stage_selector = self.page.locator(
            "[data-testid='StageAllocationRules-selector'], [data-testid*='StageAllocationRules']"
        ).first
        await stage_selector.wait_for(state="visible", timeout=15000)

        if await self._is_selector_already_set(
            stage_selector, rule_name, "Stage allocation rule", any_non_empty=True
        ):
            return

        stage_btn = stage_selector.locator("[data-testid='objectSelectorInput-button']").first
        await stage_btn.wait_for(state="visible", timeout=15000)
        await stage_btn.click()
        await self.page.wait_for_timeout(500)

        dialog = self.page.locator(
            "[data-testid*='StageAllocationRules-CQFD-dialog'], [data-testid*='CQFD-dialog'], [role='dialog']"
        ).first
        await dialog.wait_for(state="visible", timeout=15000)
        await self.wait_for_loading_to_clear(
            container=dialog, appear_timeout=3000, detach_timeout=15000
        )

        search_input = dialog.locator(
            "[data-testid='AgGridTableToolbar-StageAllocationRules-toolbar'] [data-testid*='search-input-searchInput-input'], "
            "[data-testid*='search-input-searchInput-input'], [data-testid*='search'] input, input[placeholder='Search']"
        ).first
        if await search_input.is_visible():
            await search_input.fill(rule_name)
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

        row = dialog.locator(
            f".ag-row:has-text('{rule_name}'), [role='row']:has-text('{rule_name}'), .ag-row"
        ).first
        await row.wait_for(state="visible", timeout=10000)

        checkbox = row.locator("input[type='checkbox'], [role='checkbox'], .ag-checkbox-input").first
        if await checkbox.is_visible():
            await checkbox.check(force=True)
        else:
            await row.click()
        await self.page.wait_for_timeout(500)

        ok_btn = dialog.locator(
            "[data-testid='StageAllocationRules-CQFD-firstButton'], "
            "[data-testid*='firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
        ).first
        await ok_btn.click()
        await dialog.wait_for(state="hidden", timeout=15000)
        await self.page.wait_for_timeout(1000)

    async def select_output_weights_all(self):
        """Select all items in the Output Weights dual selector."""
        await self._ensure_credit_risk_detail_expanded()

        move_all_btn = self.page.locator(
            "[data-testid='CustomItems-dualSelector-moveButton-addAll'], "
            "[data-testid*='dualSelector'][data-testid*='moveButton-addAll'], "
            "button[aria-label='Move all items to selected list'], "
            "button[aria-label='Add all']"
        ).first
        await move_all_btn.wait_for(state="visible", timeout=15000)
        if await move_all_btn.is_enabled():
            await move_all_btn.click()
            await self.page.wait_for_timeout(1000)

    async def add_existing_scenario(self, scenario_name: str):
        """Add an existing scenario set via the Risk Scenario Set table toolbar."""
        add_scen_btn = self.page.locator(
            "[data-testid='riskScenarios'] [data-testid='add-btn'], button[aria-label='Add existing scenario']"
        ).first
        await add_scen_btn.wait_for(state="visible", timeout=15000)
        await add_scen_btn.click()
        await self.page.wait_for_timeout(1000)

        dialog = self.page.locator("[role='dialog']").first
        await dialog.wait_for(state="visible", timeout=15000)

        search_input = dialog.locator(
            "[data-testid*='search-input-searchInput-input'], [data-testid*='search'] input, input[placeholder='Search']"
        ).first
        if await search_input.is_visible():
            await search_input.fill(scenario_name)
            search_btn = dialog.locator(
                "[data-testid*='search-input-searchButton'], button[aria-label='Start search']"
            ).first
            if await search_btn.is_visible():
                await search_btn.click()
            else:
                await search_input.press("Enter")
            await self.page.wait_for_timeout(1000)

        row = dialog.locator(
            f".ag-row:has-text('{scenario_name}'), [role='row']:has-text('{scenario_name}'), .ag-row"
        ).first
        await row.wait_for(state="visible", timeout=10000)
        await row.click()
        await self.page.wait_for_timeout(500)

        ok_btn = dialog.locator(
            "[data-testid*='firstButton'], [data-testid='ok-btn'], button:has-text('OK')"
        ).first
        await ok_btn.click()
        await dialog.wait_for(state="hidden", timeout=15000)
        await self.page.wait_for_timeout(1000)

    async def add_individual_adj(self, individual_adj_name: str):
        """Add individual adjustment if individual adjustment table is present."""
        ind_adj_table = self.page.locator(loc("CRA_IND_ADJS_TABLE"))
        if await ind_adj_table.is_visible():
            await self.add_item_to_table(ind_adj_table, [individual_adj_name])

    async def select_logging(self, level: str):
        """Select log level in Advanced Settings."""
        adv_header = self.page.locator(
            "[data-testid='Accordion-section-0-header'], [role='button']:has-text('Advanced Settings')"
        ).first
        log_ddn = self.page.locator(
            "[data-testid*='dropdown-loglevel-internal-dropdown'], [data-testid='dropdown-loglevel']"
        ).first

        if not await log_ddn.is_visible():
            await adv_header.scroll_into_view_if_needed()
            await adv_header.click()
            await self.page.wait_for_timeout(1000)

        await log_ddn.wait_for(state="visible", timeout=10000)
        await log_ddn.click()
        await self.page.wait_for_timeout(500)

        opt = self.page.locator(f"[role='option']:has-text('{level}'), li:has-text('{level}')").first
        await opt.wait_for(state="visible", timeout=5000)
        await opt.click()
        await self.page.wait_for_timeout(500)

    async def save_parameters(self):
        """Save parameters on the Credit Risk Analysis page."""
        save_btn = self.page.locator(
            "[data-testid='button-save_claimed_by_me'], [data-testid^='button-save_'], button:has-text('Save')"
        ).first
        if await save_btn.is_visible():
            await save_btn.click()
            await self.page.wait_for_timeout(2000)
