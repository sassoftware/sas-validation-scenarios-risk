# Changelog

All notable changes to the scenario packages published from this repository are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versions follow the cadence release scheme `YYYY.MM[.PATCH]`. `YYYY.MM` is the SAS Viya cadence
the package targets. The first release of a cadence has no patch (e.g. `2026.09`); later fixes add a patch
starting at 1 (`2026.09.1`, `2026.09.2`). Release tags are the version prefixed with `v` (e.g. `v2026.09`).
Development builds published ahead of a release add a `.dev` or `.devN` suffix (e.g. `2026.09.dev`,
`2026.09.dev2`).

## [Unreleased]

Development toward SAS Viya cadence **2026.08**.

### Changed

- Renamed the repository to `aat/sas-validation-scenarios-risk` and the plugin to `risk-scenarios`. The package is
  now `sas-validation-scenarios-risk-<version>.tar.gz` (Generic Package Registry name
  `sas-validation-scenarios-risk`). The repository is the plugin for the **risk** application group.
- Organized content by risk application: `scenarios/<application>/<scenario>/`, `resources/<application>/`
  (`data/`, `sas_program/`, `content/`) and `workload-definitions/<scenario-id>-wrkld-def.yaml`. Scenario ids under
  an application folder start with the application name. Replaced `resources/{data,sas_program,solutions}`.

### Added

- Application folders `risk-solution-1` and `risk-solution-2` (placeholders, no scenarios yet).
- `CODEOWNERS` with per-application ownership (placeholder owners).
- `tools/validate_package.py` enforces the application layout. Scenario ids under `scenarios/<application>/` must
  start with `<application>-`, and workload names must be unique across `workload-definitions/`. It warns about
  application folders without a README and about subfolders or non-YAML files in `workload-definitions/`.
- `tools/release_gitlab.sh` and `tools/validate_package.py` accept development versions with a `.dev` or `.devN`
  suffix (e.g. `2026.09.dev`), so pre-release builds can be published as tag `v2026.09.dev`.
- Initial scenario package, structured like `aat/sas-validation-scenarios-platform`: root
  `release-manifest.yaml`, `scenarios/`, `scenarios/common/`, `workload-definitions/` and `resources/`.
- `logon-smoke` scenario: `tests/logonoff.py` signs in to and out of SASLogon to smoke test the plugin, with
  workload definition `workload-definitions/logon-smoke-wrkld-def.yaml`.
- Plugin-common library `scenarios/common/auth.py` (SASLogon LDAP authentication).
- `tools/validate_package.py`, `tools/build_package.sh` and `tools/release_gitlab.sh`, which build and publish
  `sas-validation-scenarios-risk-<version>.tar.gz`.
- GitHub Actions release workflow for mirrors, disabled (manual runs only).
