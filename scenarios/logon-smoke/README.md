# logon-smoke

Smoke test for the solutions plugin. `tests/logonoff.py` opens `/SASLogon`, signs in with a user from the
configured user list, waits 5 seconds so the logs are written, and signs out.

Use it to check that the plugin installs, its config map generates (including the plugin-common
`scenarios/common/auth.py`) and a Locust workload runs against the SAS Viya deployment.

- Workload definition: `workload-definitions/logon-smoke-wrkld-def.yaml`
- Resource setup: none
- Approximate runtime: 6 seconds
