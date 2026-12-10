# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import logging
import random
from playwright.async_api import Page

from events import usernames, usernames_lock
from base_page import CycleTabs, WorkflowStatus, WorkflowTask
from cra_page import CreditRiskAnalysisPage
from cycle_page import CyclePage
from data_quality_page import DataQualityPage
from login_page import LoginPage
from report_page import ReportGenerationPage
from search_page import SearchPage

logger = logging.getLogger(__name__)


def assign_user(locust_user) -> tuple[str, str] | None:
    """Lazily assign a (username, password) pair once per Locust PlaywrightUser."""
    if not hasattr(locust_user, "user"):
        with usernames_lock:
            if len(usernames) == 0:
                logger.info("No more users in the list, skipping this run")
                return None
            user_ray = usernames.pop(random.randrange(len(usernames)))
        locust_user.user = user_ray[0]
        locust_user.password = user_ray[1]
    return locust_user.user, locust_user.password


async def step_login(page: Page, username: str, password: str) -> None:
    """Log in to SAS ACL and land on the Cycles view."""
    login_page = LoginPage(page)
    await login_page.login(username, password)


async def step_create_cycle(page: Page, params: dict) -> None:
    """Create a new ACL cycle, start workflow, and run Data Prep."""
    cycle_page = CyclePage(page)
    await cycle_page.create_cycle(params["organization"])

    version = params["version"]
    await cycle_page.fill_cycle_details(
        cycle_id=params["cycle_id"],
        description=params["cycle_id"],
        cycle_date=params["cycle_date"],
        version=version,
    )

    await cycle_page.verify_workflow(version)
    await cycle_page.start_workflow()

    await cycle_page.select_data_processing_items(
        ["Credit Portfolio", "Counterparty", "Individual Adjustments", "Risk Factor Curve"]
    )
    await cycle_page.workflow_transition(WorkflowTask.EXECUTE)
    await cycle_page.check_object_status(WorkflowStatus.PENDING)
    await cycle_page.check_active_task(WorkflowTask.DATA_QUALITY)


async def step_dq(page: Page, params: dict, open_cycle_first: bool = False) -> None:
    """Configure Data Quality rules, execute, review VA report, and approve."""
    if open_cycle_first:
        search_page = SearchPage(page)
        await search_page.open_cycle(params["cycle_id"])

    dq_page = DataQualityPage(page)
    await dq_page.select_dq_spreadsheet("ACL_DQRules-")
    await dq_page.select_credit_portfolio(f"Credit Portfolio {params['cycle_date']}")
    await dq_page.save_parameters()

    await dq_page.workflow_transition(WorkflowTask.EXECUTE)
    await dq_page.check_object_status(WorkflowStatus.PENDING)
    await dq_page.check_active_task(WorkflowTask.REVIEW_DATA_QUALITY)

    await dq_page.switch_tabview(CycleTabs.REVIEWS)
    await dq_page.verify_report_link("Data Quality Summary and")
    await dq_page.dismiss_error_toast_if_present(timeout=2000)

    await dq_page.workflow_transition(WorkflowTask.APPROVE)
    await dq_page.check_active_task(WorkflowTask.CREDIT_RISK_ANALYSIS)


async def step_cra(page: Page, params: dict, open_cycle_first: bool = False) -> None:
    """Configure Credit Risk Analysis, execute, and approve."""
    if open_cycle_first:
        search_page = SearchPage(page)
        await search_page.open_cycle(params["cycle_id"])

    cra_page = CreditRiskAnalysisPage(page)
    cyc_dt = params["cycle_date"]
    model_name = params.get("model", "ACLCurves")
    await cra_page.select_execution_table(f"Credit Portfolio {cyc_dt}", model_nm=model_name)

    await cra_page.select_curve("Risk Factor Curve")
    stage_rule = params.get("stage_rule", "ACL_Stage")
    await cra_page.select_stage_allocation_rule(stage_rule)
    await cra_page.select_output_weights_all()

    scen_dt = cyc_dt.replace("-", ".")[:-3]
    await cra_page.add_existing_scenario(f"ACL ScenarioSet - {scen_dt}")
    await cra_page.add_individual_adj(f"Individual Adjustments {cyc_dt}")
    await cra_page.select_logging("Debug")
    await cra_page.save_parameters()

    await cra_page.workflow_transition(WorkflowTask.EXECUTE)
    await cra_page.check_object_status(WorkflowStatus.PENDING)
    await cra_page.check_active_task(WorkflowTask.REVIEW_CREDIT_RISK)

    await cra_page.switch_tabview(CycleTabs.REVIEWS)
    await cra_page.workflow_transition(WorkflowTask.APPROVE)
    await cra_page.check_active_task(WorkflowTask.ATTRIBUTION_ANALYSIS)


async def step_attribution(page: Page, params: dict, open_cycle_first: bool = False) -> None:
    """Skip Attribution Analysis task."""
    search_page = SearchPage(page)
    if open_cycle_first:
        await search_page.open_cycle(params["cycle_id"])

    await search_page.workflow_transition(WorkflowTask.SKIP)
    await search_page.check_active_task(WorkflowTask.DISCLOSURE_REPORTS)


async def step_disclosure_report(
    page: Page, params: dict, open_cycle_first: bool = False
) -> None:
    """Select disclosure reports, assign data, execute, download, and approve."""
    if open_cycle_first:
        search_page = SearchPage(page)
        await search_page.open_cycle(params["cycle_id"])

    report_page = ReportGenerationPage(page)
    await report_page.select_report_items(
        [
            "Collateral Analysis",
            "Credit Quality Allowance Overview",
            "Credit Quality Analysis",
            "Credit Quality Information",
            "Days Past Due",
            "HTM Collateral Analysis",
            "HTM Credit Quality Information",
            "HTM Days Past Due",
        ]
    )
    await report_page.select_analysis_data("Credit Risk Detail")

    await report_page.workflow_transition(WorkflowTask.EXECUTE)
    await report_page.check_object_status(WorkflowStatus.PENDING)
    await report_page.check_active_task(WorkflowTask.REVIEW_DISCLOSURE)

    await report_page.switch_tabview(CycleTabs.REPORTS)
    await report_page.download_reports()

    await report_page.workflow_transition(WorkflowTask.APPROVE)
    await report_page.check_active_task(WorkflowTask.SIGN_OFF)


async def step_audit_signoff(page: Page, params: dict, open_cycle_first: bool = False) -> None:
    """Review Management Report, complete Audit Sign-Off, and verify Locked status."""
    search_page = SearchPage(page)
    if open_cycle_first:
        await search_page.open_cycle(params["cycle_id"])

    await search_page.switch_tabview(CycleTabs.PARAMETERS)
    await search_page.workflow_transition(WorkflowTask.AUDIT_SIGN_OFF)
    await search_page.check_object_status(WorkflowStatus.LOCKED)


async def step_delete_cycle(page: Page, params: dict) -> None:
    """Search for the ACL cycle, delete it, and verify removal."""
    search_page = SearchPage(page)
    await search_page.search_cycle(params["cycle_id"])
    await search_page.delete_cycle(params["cycle_id"], confirm=True)
    await search_page.verify_cycle_deleted(params["cycle_id"])
