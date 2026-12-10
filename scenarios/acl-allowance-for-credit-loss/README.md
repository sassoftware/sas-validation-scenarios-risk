# Allowance for Credit Loss (`acl-allowance-for-credit-loss`)

UI validation scenarios for **SAS Allowance for Credit Loss (ACL)** built with Locust and Async Playwright.

---

## Configuration

1. **Target Viya Server & User Credentials**
   - Configure the target Viya `hostname` in `sas-validation.yaml` (inside `sas-validation-scenarios`).
   - Provide login credentials in `users.csv` (passed via `--users-file`).

2. **ACL Workflow Parameters (`resources/acl-params.yaml`)**
   Default cycle and model parameters are defined in `scenarios/acl-allowance-for-credit-loss/resources/acl-params.yaml`:
   ```yaml
   cycle_id: "TST-2024012"
   cycle_date: "2024-12-31"
   version: "2026.09"
   model: "ACLCurves"
   stage_rule: "ACL_Stage"
   organization: "Organization > SAS Bank > SAS Bank 1"
   ```
   You can override any parameter at runtime using environment variables:
   - `ACL_CYCLE_ID` (or `CYCLE_ID`)
   - `ACL_CYCLE_DATE` (or `CYCLE_DATE`)
   - `ACL_VERSION` (or `VERSION`)
   - `ACL_MODEL`
   - `ACL_STAGE_RULE`
   - `ACL_ORGANIZATION`

3. **UI Locators (`resources/locators.yaml`)**
   - Version-specific UI locators are stored in `resources/locators.yaml` and automatically merged by `common/acl_config.py` based on `version`.

---

## Available Workloads & Tests

All workloads are defined in `workload-definitions/acl-allowance-for-credit-loss-wrkld-def.yaml`:

### 1. End-to-End Workflow (`acl-e2e`) — **Recommended**
Because the ACL cycle workflow is stateful (each stage depends on the cycle state produced by the previous stage), **run the E2E workload** for normal validation. `tests/acl_e2e.py` executes the full lifecycle in a single browser session:
1. Login to ACL
2. Delete Existing Cycle (if `cycle_id` already exists)
3. Create Cycle & Data Prep
4. Data Quality
5. Credit Risk Analysis
6. Skip Attribution Analysis
7. Disclosure Reports
8. Audit Sign-Off

### 2. Sequential Multi-Workload (`acl-workflow-sequential`)
Runs the same workflow across separate sequential Locust workloads in order:
`acl-seq-delete-cycle` → `acl-seq-create-cycle` → `acl-seq-dq` → `acl-seq-cra` → `acl-seq-attribution` → `acl-seq-disclosure-report` → `acl-seq-audit-signoff`.

#### `acl-e2e` vs. `acl-workflow-sequential`

| Aspect | `acl-e2e` (End-to-End Workflow) | `acl-workflow-sequential` (Sequential Multi-Workload) |
|---|---|---|
| **Browser & Login** | **1 browser session / 1 login**; executes all steps continuously on the same page (`open_cycle_first=False`) | **7 separate Locust runs** in sequence; each step opens a new browser, logs in, and searches/opens the cycle (`open_cycle_first=True`) |
| **Speed** | **Faster** (avoids repeating login and cycle search 6 extra times) | Slower (Locust startup/teardown and login overhead per step) |
| **Logs & Results** | Single workload folder (`acl-e2e/`) with per-step timings recorded as Locust `event`s (`01: Login...`, `02: Delete...`) | Separate `execution-logs/` and `results/` CSVs per step (`acl-seq-*`) |
| **Best For** | Standard E2E validation and CI runs (**recommended**) | Isolating per-stage Locust metrics or running individual steps as separate Kubernetes Pods/ConfigMaps |

### 3. Individual Step Workloads (Debugging / Targeted Re-runs)
Each step can also be invoked independently (requires `cycle_id` to already exist in the expected workflow state):
- `acl-delete-cycle` (`tests/acl_delete_cycle.py`)
- `acl-create-cycle` (`tests/acl_create_cycle.py`)
- `acl-dq` (`tests/acl_dq.py`)
- `acl-cra` (`tests/acl_cra.py`)
- `acl-attribution` (`tests/acl_attribution.py`)
- `acl-disclosure-report` (`tests/acl_disclosure_report.py`)
- `acl-audit-signoff` (`tests/acl_audit_signoff.py`)

### 4. Smoke Test (`acl-logonoff-smoke`)
`tests/acl_logonoff.py` opens `/SASLogon`, signs in with a user from `users.csv`, waits 5 seconds, and signs out. Use it to verify plugin installation, config generation, and basic connectivity.

---

## How to Run (Local / WSL)

```bash
cd sas-validation-scenarios
source .venv/bin/activate

# Recommended: Run full E2E workflow in a single browser session (add --headed to watch the browser)
sas-validation run ../sas-validation-scenarios-risk --local \
  --workload acl-e2e \
  --users-file ./users.csv \
  --headed
```

To run the sequential multi-workload instead:

```bash
sas-validation run ../sas-validation-scenarios-risk --local \
  --workload acl-workflow-sequential \
  --users-file ./users.csv
```

To run a single step (e.g., `acl-cra` when the cycle is already at Credit Risk Analysis):

```bash
sas-validation run ../sas-validation-scenarios-risk --local \
  --workload acl-cra \
  --users-file ./users.csv \
  --headed
```

---

## Logs & Results

When running with `--local`, generated artifacts, logs, and results are written under:
`sas-validation-scenarios/generated-workloads/generated/<workload-name>/` (for example, `acl-e2e/`):

- **Execution logs (`execution-logs/`)**:
  - `<workload>-locust.log` — Full Locust runner and Playwright step logs
  - `<workload>_error.log` — Error messages and stack traces
  - `runWorkload_<timestamp>.log` — Wrapper script execution output
  - `1-<workload>-failures.csv` & `1-<workload>-exceptions.csv` — Locust failure and exception details
- **Performance / timing results (`results/`)**:
  - `1-<workload>.csv` — Locust summary statistics and per-step `event` timings
- **Build / staging logs (`build/logs/`)**:
  - `createWorkloadArtifacts_<timestamp>.log` — Workload artifact generation log
