# Contract: Workflow syntax and job-start behavior

This contract describes the job-level `external-secrets` key: its grammar, how it is evaluated, and the messages users see. It is a Gitea extension. Prior art is GitLab's job `secrets:` keyword (see [research.md](../research.md) R1).

## Grammar

`external-secrets` is allowed only in jobs that have `runs-on`. It goes in `stepsJobKeys` in `modules/actions/jobparser/validate.go`. Using it in a `uses:` caller job is a workflow validation error:

```text
job <id>: Unexpected value 'external-secrets'
```

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production            # optional; now parsed and kept by Gitea
    external-secrets:
      DB_PASSWORD:                     # secret name: services/secrets.ValidateName rules, upper-cased
        connection: org-vault          # literal, required
        path: secret/data/payments/db  # required unless passthrough; may contain ${{ }}
        key: password                  # required for vault; optional for aws-secrets-manager (whole SecretString)
        version: "3"                   # optional; may contain ${{ }}; omitted = latest
      REGION_TOKEN:
        connection: org-vault
        path: ${{ format('secret/data/payments/{0}/token', inputs.region) }}
        key: value
      VAULT_TOKEN:
        connection: org-vault
        passthrough: true              # literal bool; mutually exclusive with path/key/version
    steps:
      - run: ./deploy
        env:
          PGPASSWORD: ${{ secrets.DB_PASSWORD }}
          VAULT_TOKEN: ${{ secrets.VAULT_TOKEN }}
```

### Static validation

These checks run when the workflow is parsed, and an invalid workflow is reported like any other parse error:

- `external-secrets` must be a mapping. Each name must pass `ValidateName`. Names are case-insensitively unique within the job.
- Each entry is a mapping with only these keys: `connection`, `path`, `key`, `version`, `passthrough`.
- `connection` must be a non-empty literal, so it cannot contain `${{`.
- `passthrough` must be absent or a literal boolean. When it is `true`, `path`, `key` and `version` must be absent. When it is not, `path` is required.

### Evaluation at job start

- `path`, `key` and `version` are evaluated with `jobparser.NewInterpeter`. Available contexts are `github`, `inputs`, `matrix`, `strategy`, `needs` and `vars`. `secrets` and `env` are not available.
- The `environment` name, plain or `environment.name`, is evaluated the same way.
- Evaluation errors produce the outcome `invalid_reference`.
- After evaluation:
  - `path` must satisfy the path rules below.
  - `key` must be 1–255 bytes, printable, with no `/`.
  - `version` must match `^[A-Za-z0-9-]{1,64}$`. Vault versions are integers. AWS versions are VersionId UUIDs.

### Path rules (FR-013)

- No leading or trailing `/`.
- Segments are split on `/`.
- Every segment matches `^[A-Za-z0-9_+=@-][A-Za-z0-9._+=@-]*$` and is not `.` or `..`.
- The total length is at most 1024 bytes.
- Anything else is `invalid_path`. That includes empty segments, `%`, `\`, `*`, `?`, whitespace and control characters.

A grant prefix covers a path when the prefix's segments equal the path's leading segments. Example: `secret/data/payments` covers `secret/data/payments/db`, but not `secret/data/payments-old/db`.

## Name precedence

An external secret with the same name as a stored org or repository secret replaces it for that job, because it is the more explicit declaration. `GITEA_TOKEN` and `GITHUB_TOKEN` cannot be shadowed, because `ValidateName` rejects the prefixes.

Reusable workflows:

- `external-secrets` in a called workflow's job is resolved under the **calling run's** repository, grants and identity. The JWT's `job_workflow_ref` names the called workflow.
- `secrets: inherit` and explicit secret mappings in the caller do not apply to external secrets. They are declared and resolved per job.

## Job-start sequence

This runs in `PickTask`, after the job is claimed:

1. If the job has no `external-secrets`, nothing changes.
2. If `[actions.external_secrets] ENABLED = false`, all references fail with `not_enabled`.
3. If the run is a fork pull request (`IsForkPullRequest`):
   - if the event is not `pull_request_target`, all references fail with `fork_refused`;
   - if it is `pull_request_target`, a reference can only be permitted through a grant with `allow_pull_request_target`. Approval of the run does not change this.
4. Gitea parses and evaluates every reference. It then runs the permission check of [data-model.md](../data-model.md) (Grant matching) with no backend calls.
5. If any reference failed in steps 2–4, the remaining ones are recorded as `skipped`, and the job fails with **no backend call**.
6. Otherwise, references are grouped by connection. For each connection, Gitea mints one JWT, makes one login, and reads the references concurrently, all under the concurrency and timeout limits.
7. On any failure:
   - leases issued so far are revoked;
   - all outcomes are recorded;
   - the failure block below is written to the task log;
   - the task is stopped as failed, and the runner receives no task.
8. On success:
   - values are added to the runner task's `Secrets` map, where the runner masks them;
   - fingerprints and resolution records are stored;
   - leases are recorded;
   - audit events are written.

## User-facing failure messages

The job log shows one line per failed reference, then a summary line:

```text
External secrets could not be resolved, the job did not start:
  DB_PASSWORD (org-vault secret/data/payments/db#password): reference not permitted
  VAULT_TOKEN (org-vault passthrough): passthrough not enabled for this connection
```

| Outcome | Message | Side |
|---|---|---|
| `not_enabled` | external secrets are not enabled on this instance | Gitea |
| `fork_refused` | external secrets are not available to pull requests from forks | Gitea |
| `connection_unavailable` | connection not found or not available to this repository | Gitea (also used for disabled, deleted, other-org and user-owned repos) |
| `not_permitted` | reference not permitted | Gitea (never reveals whether the path exists) |
| `invalid_path` | invalid path | Gitea |
| `invalid_reference` | invalid reference: `<evaluation error>` | Gitea |
| `passthrough_disabled` | passthrough not enabled for this connection | Gitea |
| `passthrough_ttl_exceeded` | backend token lifetime exceeds the job time limit | Backend configuration |
| `denied_by_backend` | denied by backend | Backend |
| `not_found` | not found in backend | Backend |
| `key_not_found` | key not found in secret | Backend |
| `version_unavailable` | version not available | Backend |
| `unreachable` | backend unreachable | Network |
| `timeout` | backend timed out | Network |
| `denied_by_egress_policy` | backend host not allowed by instance policy | Instance policy |
| `skipped` | not attempted because another reference failed | — |

Backend response bodies never appear in messages, logs or records.

## Job outputs

During `UpdateTask`, an output whose value contains any resolved value is dropped. A line of 4 or more bytes from a multi-line value also counts. Gitea adds a warning line to the task log:

```text
Output "<name>" was not saved because it contains an external secret.
```

Dependent jobs see the output as unset.
