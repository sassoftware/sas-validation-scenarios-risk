# Workload Definitions

This folder holds the workload definitions for scenario execution. Each scenario has its own workload
definition, named `<scenario-id>-wrkld-def.yaml`. You can build mixed or custom workloads from these.

Keep this folder **flat**: the framework only reads `.yaml`/`.yml` files directly in `workload-definitions/`
and ignores subfolders. Application scenario ids start with the application name, so files group by
application when sorted (e.g. `risk-solution-1-*`). Workload names (`workload-definition-specs[].name`) must be
unique across all files in the plugin.

Inside a workload, `scenario-config` and `path` are relative to the `scenarios/` folder and include the
application folder (e.g. `risk-solution-1/my-scenario/scenario-config.yaml`). `task` must match the test file
name exactly, including letter case.

| Application | Scenario | Workload definition | Concurrent users |
|---|---|---|---|
| _plugin_ | **logon-smoke** | logon-smoke-wrkld-def.yaml | 1 |
