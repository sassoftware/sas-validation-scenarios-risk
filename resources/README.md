# Resources

Content that gets provisioned into SAS Viya before the scenarios run. Each application has its own folder:

```
resources/
  <application>/
    data/          # data sets to load into CAS
    sas_program/   # SAS programs (upload with SAS Studio)
    content/       # other SAS content the application's scenarios use (reports, models, exports, ...)
```

| Application | Folder |
|---|---|
| risk-solution-1 | `risk-solution-1/` |
| risk-solution-2 | `risk-solution-2/` |

Reference these files from a scenario's `required-resources`. Paths are relative to the package root, e.g.
`resources/risk-solution-1/data/my-table.csv`.

Files that must be mounted into the test pod instead go in a `resources/` folder inside the scenario and are
declared as `type: resource` dependencies in its `scenario-config.yaml`.
