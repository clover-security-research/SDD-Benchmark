# Contract: Workflow Syntax

## `jobs.<job_id>.external-secrets`

Allowed on jobs with `steps` (not on `uses:` caller jobs). A mapping from secret name to reference.

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    external-secrets:
      DB_PASSWORD:
        connection: prod-vault
        path: secret/data/apps/${{ inputs.app }}/db
        key: password
      API_KEY:
        connection: prod-aws
        path: apps/billing/api-key
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
          API_KEY: ${{ secrets.API_KEY }}
```

| Field | Required | Rules |
|---|---|---|
| name (mapping key) | yes | same rules as a stored secret name; case-insensitive; not `GITHUB_TOKEN` or `GITEA_TOKEN` |
| `connection` | yes | literal connection name; no expressions |
| `path` | yes | backend-native path; may contain `${{ }}` expressions over `github`/`gitea`, `inputs`, `vars`, `needs`, `matrix` and `strategy` |
| `key` | Vault: yes. AWS: optional | literal; no expressions. Omitted on AWS: the whole secret string |

## Behaviour

- The value is available as `${{ secrets.NAME }}` in that job only and is masked like a stored secret.
- Checked when the workflow is parsed; a violation makes the workflow invalid: the shape above, expressions in `connection` or `key`, a context in `path` other than those listed.
- Checked when the job starts, in this order; the first failure fails the job before any step, with the reason in the job summary:
  1. the feature is enabled;
  2. the run is not one that stored secrets are withheld from;
  3. in a called workflow, every caller up the chain used `secrets: inherit`;
  4. no declared name collides with a stored secret available to the job;
  5. each `path`, after expressions are filled in, is well-formed;
  6. each connection is available to the run's repository, and each path is within the repository's granted prefixes;
  7. the backend returns every value within the resolution deadline.
- No backend is called unless checks 1 to 6 pass for every reference of the job.
- The key is removed from the payload sent to runners.
- Every start of a job, including a re-run, resolves again.

## Job summary

A job that resolved references gets a summary section listing name, connection, path and key for each. A job that failed resolution gets a section listing each reference and its reason. Neither contains values or backend output.

## Messages

| Reason | Message |
|---|---|
| `feature_disabled` | External secrets are disabled on this instance. |
| `untrusted_run` | External secrets are not available to runs from fork pull requests. |
| `not_passed` | External secrets are available to a called workflow only when its caller uses `secrets: inherit`. |
| `not_available` | Connection `<name>` is not available to this repository. |
| `path_not_granted` | Path `<path>` on connection `<name>` is outside the paths granted to this repository. |
| `invalid_reference` | Reference `<NAME>` is invalid: `<what>`. |
| `backend_denied` | The backend denied reading `<path>` on connection `<name>`. |
| `not_found` | `<path>` or key `<key>` was not found on connection `<name>`. |
| `backend_unavailable` | The backend of connection `<name>` could not be reached. |
| `timeout` | Resolving external secrets took too long. |

## Not in 1.29

There is no syntax to request a backend token (passthrough) and none to pin a secret version.
