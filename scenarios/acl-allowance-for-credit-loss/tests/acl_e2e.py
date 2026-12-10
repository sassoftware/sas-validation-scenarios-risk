# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import logging
from locust import task
from locust_plugins.users.playwright import PageWithRetry, PlaywrightUser, event, pw

from events import *  # noqa: F401,F403
from exception import exception_handling
from acl_config import get_test_parameters
from acl_steps import (
    assign_user,
    step_attribution,
    step_audit_signoff,
    step_cra,
    step_create_cycle,
    step_delete_cycle,
    step_disclosure_report,
    step_dq,
    step_login,
)
from acl_utils import DEFAULT_TIMEOUT


class AclE2E(PlaywrightUser):
    logger = logging.getLogger(__name__)
    multiplier = 1

    @task
    @pw
    async def run_e2e(self, page: PageWithRetry):
        creds = assign_user(self)
        if not creds:
            return
        username, password = creds
        params = get_test_parameters()
        page.set_default_timeout(timeout=DEFAULT_TIMEOUT)

        steps = [
            ("01: Login to ACL", lambda: step_login(page, username, password)),
            ("02: Delete Existing Cycle", lambda: step_delete_cycle(page, params)),
            ("03: Create Cycle & Data Prep", lambda: step_create_cycle(page, params)),
            ("04: Data Quality", lambda: step_dq(page, params, open_cycle_first=False)),
            ("05: Credit Risk Analysis", lambda: step_cra(page, params, open_cycle_first=False)),
            ("06: Skip Attribution Analysis", lambda: step_attribution(page, params, open_cycle_first=False)),
            ("07: Disclosure Reports", lambda: step_disclosure_report(page, params, open_cycle_first=False)),
            ("08: Audit Sign-Off", lambda: step_audit_signoff(page, params, open_cycle_first=False)),
        ]

        for label, fn in steps:
            async with event(self, label):
                try:
                    await fn()
                except Exception:
                    await exception_handling(f"Failed at step: {label}", username)
                    raise
