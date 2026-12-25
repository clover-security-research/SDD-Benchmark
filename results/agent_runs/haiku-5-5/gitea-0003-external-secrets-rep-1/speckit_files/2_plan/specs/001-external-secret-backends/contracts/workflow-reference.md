# Contract: Workflow reference syntax and resolution errors

**Feature**: `001-external-secret-backends` | **Spec**: FR-008 to FR-013, FR-015, FR-016, FR-020, FR-028, FR-033

## Syntax

```yaml
env:
  DB_PASSWORD: ${{ secrets.ext('prod-vault', 'kv/data/services/${{ inputs.service }}', 'db_password') }}
```

- Form: `secrets.ext(<connection>, <path>, <key>)`, with exactly three arguments (FR-008).
- Each argument is an expression. Literal strings are the common case. Path arguments may include workflow context and inputs (FR-009); they are evaluated per job, before any backend read.
- Allowed wherever a stored secret is allowed (FR-008), including the job-level and step-level `env:`, `run:`, and `with:`, and the caller `secrets:` mapping of a reusable workflow call.
- An empty path or key after evaluation fails the job. There is no fallback path (spec edge case).
- The reference form is fixed by the spec. The runner never sees `secrets.ext`. It sees `secrets['<generated-name>']`, which is rewritten by the server (research Decision 1).

## Resolution at job start

1. The server evaluates all arguments for the job.
2. Each distinct `(connection, path, key)` is resolved once (FR-013).
3. Checks run in this order, and each failure fails the job before any step runs (FR-010):
   1. Instance switch on (FR-036).
   2. Fork check: the task is from a fork pull request (FR-020). Denied with no backend call and no token or lease.
   3. Connection exists and is enabled, and the job's repository and environment are permitted by the policy (FR-015). No backend call happens before this.
   4. Backend resolution (cache, then backend).
4. Values are added to `Task.Secrets` under the generated names. Resolution events are recorded (FR-032).

## Error messages

Denied, not-existing, and not-permitted cases produce the same message, so the requester cannot tell which connections exist (FR-016, US3-3):

```text
External secret could not be resolved: connection 'prod-vault', path 'kv/data/services/billing', key 'db_password'.
```

Other failures name the connection, path, and key, and never a value (FR-012, SC-009):

| Case | Message form |
| :--- | :--- |
| Path or key not found | `... not found: connection 'X', path 'P', key 'K'.` |
| Backend unreachable | `... backend unreachable: connection 'X' (checked at <time>).` |
| Instance switch off | `External secrets are not enabled on this instance.` (FR-036) |
| Fork pull request | `External secrets are not available for pull requests from forks.` (FR-020) |
| Passthrough requested on a non-passthrough connection | `Passthrough is not enabled for connection 'X'.` (US7-1) |
| Lease cannot be renewed | `Lease for connection 'X' could not be renewed; the job was cancelled.` (FR-026) |

Messages are shown in the job's failure output through the same path used for invalid workflows (research Decision 2).

## Job summary

The job summary lists each external reference the job resolved, with connection, path, key, and cache outcome (`hit` or `miss`). It never contains a value (FR-033, US8-1).

## Passthrough request

Passthrough is requested through the same expression family, `secrets.ext_passthrough('<connection>')` (name to be confirmed during tasks). It is refused unless the connection has passthrough enabled, the job's repository is permitted, and the job is not from a fork (FR-029, FR-030, FR-020). Vault only in 1.29 (research Decision 5). A token expires no later than the job's end and is masked (FR-030).
