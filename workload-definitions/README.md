# Workload Definitions

This folder holds the workload definitions for scenario execution. Each scenario has its own workload
definition, named `<scenario-id>-wrkld-def.yaml`. You can build mixed or custom workloads from these.

Inside a workload, `scenario-config` and `path` are relative to the `scenarios/` folder, and `task` must
match the test file name exactly, including letter case.

| Scenario | Workload definition | Concurrent users |
|---|---|---|
| **logon-smoke** | logon-smoke-wrkld-def.yaml | 1 |
