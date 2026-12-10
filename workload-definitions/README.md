# Workload Definitions

This folder holds the workload definitions for scenario execution. Each scenario has its own workload
definition, named `<scenario-id>-wrkld-def.yaml`. You can build mixed or custom workloads from these.

Keep this folder **flat**: the framework only reads `.yaml`/`.yml` files directly in `workload-definitions/`
and ignores subfolders. Application scenario ids start with the application name, so files group by
application when sorted (e.g. `acl-*`). Workload names (`workload-definition-specs[].name`) must be
unique across all files in the plugin.

Inside a workload, `scenario-config` and `path` are relative to the `scenarios/` folder and start with the
application folder (e.g. `acl-allowance-for-credit-loss/scenario-config.yaml` and
`acl-allowance-for-credit-loss/tests`). `task` must match the test file name exactly, including letter case.

| Application | Scenario | Workload definition | Workloads | Concurrent users |
|---|---|---|---|---|
| ACL | **acl-allowance-for-credit-loss** | acl-allowance-for-credit-loss-wrkld-def.yaml | `acl-logonoff-smoke`, `acl-e2e`, `acl-workflow-sequential`, and one per workflow step (`acl-create-cycle`, `acl-dq`, `acl-cra`, `acl-attribution`, `acl-disclosure-report`, `acl-audit-signoff`, `acl-delete-cycle`) | 1 |
