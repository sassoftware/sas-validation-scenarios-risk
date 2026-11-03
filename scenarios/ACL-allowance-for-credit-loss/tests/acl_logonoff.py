# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

from venv import logger

from events import *
from auth import *
from exception import *
from locust_plugins.users.playwright import PlaywrightUser, pw, event, PageWithRetry
import traceback
import asyncio
import logging
from locust import runners

class logonOff(PlaywrightUser):

    logger = logging.getLogger(__name__)
    multiplier = 1
    TIMEOUT_SHORT = 20000
    TIMEOUT_LONG =  60000

    @task
    @pw
    async def logon_off (self, page: PageWithRetry):

        # Lazily assign a user/password once per browser session, the first
        # time this session's task executes. We do this here (rather than in
        # on_start) because this Playwright plugin executes on_start and the
        # @pw-decorated task on two different underlying objects — an
        # instance attribute set in on_start is not visible from the task.
        # The hasattr check means each session still only picks a username
        # once and reuses it across subsequent iterations of the same task.
        if not hasattr(self, "user"):
            with usernames_lock:
                if len(usernames) == 0:
                    self.logger.info("No more users in the list, skipping this run")
                    return
                user_ray = usernames.pop(random.randrange(len(usernames)))
            self.user = user_ray[0]
            self.password = user_ray[1]

        browser = self.browser
        context = self.browser_context

        page.set_default_timeout(timeout=self.TIMEOUT_LONG)

        self.logger.info(f"Starting new logon_off test for user {self.user}")

        async with event(self, "01: Authenticating to SASLanding"):
            logging.info(f"{self.user} is Authenticating to SASLanding")
            try: 
                await page.goto("/SASLanding")
                await page.get_by_label("User ID:").click()
                await page.get_by_label("User ID:").fill(self.user)
                await page.get_by_label("Password:").click()
                await page.get_by_label("Password:").fill(self.password)
                logging.info(f"Logging in as user: {self.user}")
                #logging.info(f"Password is as follows: {self.password}")
                await page.get_by_role("button", name="Sign in").click()

                assumable_dialog = page.locator("#nonModal").filter(has_text="Assumable Groups")
                try:
                    await assumable_dialog.wait_for(state="visible", timeout=5000)
                    await assumable_dialog.get_by_role("button", name="No").click()
                    logging.info(f"Assumable Groups dialog dismissed for: {self.user}")
                    logging.info(f"No Assumable Groups dialog for: {self.user} (not an admin)")
                except Exception: 
                    logging.info(f"No Assumable Groups dialog for: {self.user} (not an admin)")
                await expect(page.get_by_text("SAS® Viya®")).to_be_visible(timeout=30000)
                await expect(page.get_by_test_id("LandingAppRootBanner-appSwitcher")).to_be_visible(timeout=30000)
                logging.info(f"Authentication Successful for: {self.user}")
            except Exception:
                logging.error(f"Failed to authenticate user: {self.user}")        
                try:
                    await exception_handling("Failed to Authenticate", {self.user})
                except Exception:
                    logger.exception("exception_handling itself failed")
                raise   # indented inside the except

        async with event(self, "02: ACL Navigation"):
            await page.get_by_test_id("LandingAppRootBanner-appSwitcher").click()
            option = page.get_by_role("option", name="Allowance for Credit Loss")
            await option.click()             
            await expect(page.locator("iframe[title=\"SAS\"]").content_frame.get_by_test_id("Home")).to_be_visible(timeout=30000)
            await page.locator("iframe[title=\"SAS\"]").content_frame.get_by_test_id("Home").click()
            await expect(page.locator("iframe[title=\"SAS\"]").content_frame.get_by_text("SAS® Allowance for Credit Loss")).to_be_visible(timeout=30000)
            await page.locator("iframe[title=\"SAS\"]").content_frame.get_by_text("SAS® Allowance for Credit Loss").click()

        async with event(self, "03: ACL Logout"):
            app = page.frame_locator("#riskcirrus_acl_iframe")
            await app.get_by_role("button", name=re.compile(r"Application options")).click(timeout=15000)

            sign_out = app.get_by_text("Sign out", exact=True)
            await sign_out.wait_for(state="visible", timeout=10000)
            await sign_out.click()





