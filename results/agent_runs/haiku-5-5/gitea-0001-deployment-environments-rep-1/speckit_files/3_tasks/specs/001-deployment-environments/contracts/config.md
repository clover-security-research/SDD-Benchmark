# Contract: configuration and workflow keys

## Instance switch

```ini
[actions]
ENVIRONMENTS_ENABLED = false
```

- Read into `Actions.Environments.Enabled` in `modules/setting/actions.go`. Default `false` (FR-038).
- Also added to `custom/conf/app.example.ini` with a comment. A companion PR to the configuration cheat sheet is needed (`docs/development.md`, "Creating new configuration options").
- With the switch off:
  - the Environments settings entry is hidden and its routes return `404`;
  - the environment API returns `404`;
  - a job declaring `environment:` runs without environment values and the run log shows one line saying environments are disabled on this instance (FR-038).

## Workflow key

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production        # string form
    # or
    environment:                   # mapping form
      name: production
      url: https://example.com
    steps:
      - run: ./deploy.sh
```

- Accepted by `modules/actions/jobparser` (research.md item 1). Any other type is a workflow parse error with a message naming the job.
- `name` is required in the mapping form. `url` is optional and shown on the deployment; it is not used for any request.
- Name resolution (FR-005): the repository's environments first, then the owning organization's (no organization environments exist in 1.28, so this lookup finds nothing). If neither matches, the job fails with the reason `environment "<name>" not found`.
- Expressions are not evaluated in `environment:` in 1.28. A value containing `${{` fails the job with a clear reason.
