# sas-validation-scenarios-risk

This is the **risk** package plugin for the SAS Validation scenarios. This package contains scenarios that tests SAS Viya 4 Risk applications. 

The [sas-validation-scenarios](https://github.com/sas-validation-scenarios) execution framework consumes
this package as a **plugin**. It works the same way as the
[sas-validation-scenarios-platform](https://github.com/sas-validation-scenarios-platform) plugin, for a
different application group.

This repository holds **scenario content only** which are: tests, workload definitions and the resources those tests use.
The execution framework, generators and `sas-validation` CLI stay in the framework repository. The framework and
the plugins are released independently. This repository publishes one versioned scenario package that covers all the available
risk applications in thsi repository. You install and run it with the `sas-validation` CLI.

## Package layout

Plugin name: `risk-scenarios`

The repository root is the plugin root. Each risk application has its own folder inside `scenarios/`, and its workload definitions are prefixed with the application name:

```
release-manifest.yaml              # package identity + list of included scenarios
CODEOWNERS                         # per-application ownership
scenarios/
  common/                          # plugin-common libraries shared by every application
  <risk-application>/                   # one folder per risk application
    common/                        # application specific libraries shared by tests
    resources/                     # resources shared by all tests
    README.md                      # application overview and scenario table
    scenario-config.yaml           # 
    tests/                         # README.md, scenario-config.yaml, tests/
workload-definitions/              # flat: <scenario-id>-wrkld-def.yaml
tools/                             # validation, packaging and release scripts (not packaged)
```

The framework requires `scenarios/`, `workload-definitions/` and `resources/` at the plugin root and reads
`workload-definitions/` flat. That's why applications are folders inside these directories rather than
top-level folders.

## SAS Viya 4 Risk Applications

| Application | Description | Last Validated |
|---|---|---|
| [ACL: Allowance for Credit Loss](scenarios/ACL-allowance-for-credit-loss/README.md) | [README.md](./scenarios/ACL-allowance-for-credit-loss/README.md) | **2026.09** |

## Adding an application

1. Create `scenarios/<application>/README.md` (copy `scenarios/risk-solution-1/README.md`).
3. Add the application to `CODEOWNERS` (its `scenarios/`, `resources/` and `workload-definitions/<application>-*`
   paths) and to the [Applications](#applications) table above.

Use a lowercase, hyphenated name. It becomes the prefix of every scenario id and workload definition file of the
application.

## Adding a scenario to an application

1. Create `scenarios/<application>/<scenario>/` with a `README.md`, a `tests/` folder holding the Locust test
   files and a `scenario-config.yaml`. The scenario id is `<application>-<scenario>`:

   ```yaml
   scenario-config:
     id: risk-solution-1-my-scenario   # must start with the application name and match release-manifest.yaml
     display-name: My Scenario
     runtime: locust
     entrypoints:                     # relative to the scenario directory
       - tests/my_test.py
     workload-definitions:            # relative to the package root
       - workload-definitions/risk-solution-1-my-scenario-wrkld-def.yaml
     required-resources: []           # relative to the package root, e.g. resources/risk-solution-1/data/x.csv

     name: risk-solution-1-my-scenario
     description: What this scenario exercises
     dependencies:
       - type: common                 # framework file, relative to framework/execution/common
         path: framework/execution/common
         file: events.py
       - type: common
         path: framework/execution/common
         file: exception.py
       - type: plugin-common          # library shipped in this package (scenarios/common)
         path: scenarios/common
         file: auth.py
   ```

   - The file must be named `scenario-config.yaml`, because workload definitions reference it by path.
   - Keep the `dependencies` block. It drives config map generation and is read separately from the manifest
     fields. List every module the tests import (`events`, `exception`, `auth`, ...). See
     `scenarios/logon-smoke/scenario-config.yaml` for all dependency types.
   - Put helpers shared by several scenarios or applications in `scenarios/common/` and declare them as
     `plugin-common`. Their file names must not clash with framework `common` files.

2. Add `workload-definitions/<scenario-id>-wrkld-def.yaml` directly in `workload-definitions/` (no subfolders).
   Copy `logon-smoke-wrkld-def.yaml` and add one workload per test. `scenario-config` and `path` are relative to
   `scenarios/` and include the application folder (e.g. `risk-solution-1/my-scenario/scenario-config.yaml` and
   `risk-solution-1/my-scenario/tests`). `task` must match the test file name exactly. Workload names must be unique
   across the plugin, so prefix them with the scenario id. List the file in `workload-definitions/README.md`.

3. Register the scenario in `release-manifest.yaml`:

   ```yaml
   scenarios:
     - id: risk-solution-1-my-scenario
       path: scenarios/risk-solution-1/my-scenario
   ```

4. Add any content the scenario needs (see below), update the scenario tables in this README and in the
   application's README, and add an entry under `## [Unreleased]` in `CHANGELOG.md`.

5. Run `python3 tools/validate_package.py`.


## Validating changes

Validate the package before opening a merge request:

```bash
python3 tools/validate_package.py            # add --strict to fail on warnings
# With the framework CLI installed:
for id in $(python3 -c "import yaml;print(' '.join(s['id'] for s in yaml.safe_load(open('release-manifest.yaml'))['scenarios']))"); do
  sas-validation validate . --scenario "$id"
done
```

The validator checks the manifest, scenario ids, entrypoints, workload definitions and required resources. It
also enforces the application layout: scenario ids under `scenarios/<application>/` must start with
`<application>-`, and workload names must be unique across `workload-definitions/`. It warns about test files or
scenario folders that exist but are not registered, application folders without a README, and subfolders in
`workload-definitions/` (the framework ignores them).

## Versioning and cadence

SAS Viya changes between cadences, so scenario content is maintained per cadence:

- **Branch**: a mutable maintenance line for one cadence, e.g. `2026.08`. `main` holds the latest cadence.
- **Version**: `YYYY.MM` for the first release of a cadence (e.g. `2026.08`), then `YYYY.MM.N` with N >= 1 for
  patches (e.g. `2026.08.1`). `YYYY.MM.0` is not valid; use `YYYY.MM`.
- **Tag**: an immutable release cut from that branch, named `v<version>`, e.g. `v2026.08` or `v2026.08.1`.
- **Release asset**: `sas-validation-scenarios-risk-<version>.tar.gz` plus a SHA-256 checksum, published to
  the project's Generic Package Registry and linked from the GitLab release.

Consumers install by version, never by branch. Use the package whose `viya-cadence` matches your SAS Viya
deployment.

### Cutting a release

Releases are published from your machine with the GitLab CLI, so no CI runner is needed. One-time setup:

```bash
brew install glab gnu-tar
python3 -m pip install PyYAML
glab auth login --hostname gitlab.sas.com   # token with the api scope, Developer role or higher
```

1. On the cadence branch, set `version` in `release-manifest.yaml` to the release version, quoted
   (e.g. `version: "2026.08.1"`, or `"2026.08"` for the cadence's first release), and add a `## [2026.08.1]`
   section to `CHANGELOG.md`. That section becomes the release notes.
2. Run `python3 tools/validate_package.py --tag v2026.08.1`.
3. Commit and push the branch. Do not create the tag yourself.
4. Run `tools/release_gitlab.sh 2026.08.1 --dry-run` to check everything, then `tools/release_gitlab.sh 2026.08.1`.
   It validates and builds the package, creates tag `v2026.08.1` on the pushed HEAD commit, uploads the archive
   and checksum to the Generic Package Registry and creates the GitLab release.
   - `GITLAB_HOST` selects another GitLab instance.
   - `--skip-changelog` releases without a `CHANGELOG.md` section (notes default to `Scenario package <version>`).
   - `--replace [--yes]` deletes and republishes an existing release (Maintainer role required).

`.github/workflows/release.yml` can publish the same assets from a GitHub mirror. It is **disabled**: it only
runs when started by hand on a `v<version>` tag. Uncomment its `push` trigger to enable it.

To build an archive locally (GNU tar required):

```bash
tools/build_package.sh 2026.08 /tmp
```

## License

Apache 2.0.
