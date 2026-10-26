# Resources

Content that gets provisioned into SAS Viya before the scenarios run, shared by every scenario in this package.
Reference these files from a scenario's `required-resources` (paths relative to the package root, e.g.
`resources/data/my-table.csv`).

| Folder | Content |
|---|---|
| `data/` | data sets to load into CAS |
| `sas_program/` | SAS programs (upload with SAS Studio) |
| `solutions/<solution>/` | solution-specific content, one folder per solution |

Files that must be mounted into the test pod instead go in a `resources/` folder inside the scenario and are
declared as `type: resource` dependencies in its `scenario-config.yaml`.
