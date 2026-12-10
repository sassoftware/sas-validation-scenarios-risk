# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import logging
from locust import task
from locust_plugins.users.playwright import PageWithRetry, PlaywrightUser, event, pw

from events import *  # noqa: F401,F403
from exception import exception_handling
from acl_config import get_test_parameters
from acl_steps import assign_user, step_create_cycle, step_login
from acl_utils import DEFAULT_TIMEOUT


class AclCreateCycle(PlaywrightUser):
    logger = logging.getLogger(__name__)
    multiplier = 1

    @task
    @pw
    async def create_cycle(self, page: PageWithRetry):
        creds = assign_user(self)
        if not creds:
            return
        username, password = creds
        params = get_test_parameters()
        page.set_default_timeout(timeout=DEFAULT_TIMEOUT)

        async with event(self, "01: Login to ACL"):
            try:
                await step_login(page, username, password)
            except Exception:
                await exception_handling("Failed to login to ACL", username)
                raise

        async with event(self, "02: Create Cycle & Data Prep"):
            try:
                await step_create_cycle(page, params)
            except Exception:
                await exception_handling("Failed to create cycle", username)
                raise
