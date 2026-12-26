# Contract: Workflow Syntax and Job Behavior

## The `external-secrets` job key

Allowed on jobs that have `steps` (including jobs inside a called reusable workflow). Not allowed
on a job that calls a reusable workflow with `uses`.

```yaml
jobs:
  <job_id>:
    external-secrets:
      <SECRET_NAME>:
        connection: <connection name>     # required, literal
        path: <backend path>              # required, may contain ${{ }}
        key: <field name>                 # literal; required for vault, optional for aws
        version: <version>                # optional, literal; latest when omitted
      <TOKEN_NAME>:
        connection: <connection name>
        passthrough: true                 # no path, key or version
```

The job reads the result as `${{ secrets.<SECRET_NAME> }}`. It is masked in logs like any stored
secret.

| Rule | Behavior |
|------|----------|
| `<SECRET_NAME>` | Same naming rules as stored secrets; `GITHUB_TOKEN` and `GITEA_TOKEN` are rejected. Shadows a stored secret of the same name for this job only |
| `connection` | Matched case-insensitively against connections of the organization that owns the repository the run executes in. Nothing else is searched |
| `path` expressions | Contexts available: `github`, `gitea`, `inputs`, `vars`, `matrix`, `strategy`, `needs`. Evaluated once; the result is plain text and is not evaluated again |
| Final `path` | Segments of `[A-Za-z0-9_.@=+-]` separated by single `/`; no `.` or `..` segment, no leading or trailing `/`, at most 512 bytes. Otherwise refused, never corrected |
| Vault `path` | Full logical path including the mount, e.g. `secret/apps/billing/db` |
| AWS `path` | Secret name, e.g. `apps/billing/db` |
| `version` | Vault KV v2 version number, or AWS version ID. Refused on Vault mounts that are not KV v2 |
| Duplicate references | The same connection, path and version is read from the backend once per job |
| Structure errors | A malformed `external-secrets` block makes the workflow file invalid, reported like other invalid workflow files |

## When a job starts

Every reference is resolved after a runner picks the job and before the job is handed to it.

- All references resolve → the job starts with the values in its `secrets` context.
- Any reference is refused or fails → the job is marked failed, no step runs, no value from any
  reference is delivered, and anything already issued by the backend for this job is released.
- Total time is bounded by `[actions] EXTERNAL_SECRETS_RESOLVE_TIMEOUT`.

Jobs triggered by a pull request from a fork never cause a backend call, approved or not. Runs of
`pull_request_target` use the base repository's workflow and are resolved normally, with all grant
checks applied to the final path.

## Reason categories shown to workflow authors

Shown in the job view next to each reference. No backend response text is ever shown.

| Reason | Meaning |
|--------|---------|
| `feature_disabled` | External secrets are not enabled on this instance |
| `untrusted_trigger` | The run was triggered by a pull request from a fork |
| `invalid_reference` | The reference or its final path is not valid |
| `unresolvable_at_job_start` | The path depends on a value that is not known when the job starts |
| `connection_unavailable` | No usable connection with this name for this repository. Deliberately covers both "does not exist" and "repository not permitted" |
| `path_not_granted` | The final path is outside what this repository may read |
| `backend_denied` | The backend refused the job's identity or the read |
| `not_found` | The path, key or version does not exist, or the version is disabled or destroyed |
| `backend_unreachable` | Timeout, network or TLS failure, or the destination is blocked by the outbound network policy |
| `backend_error` | Any other backend failure |
| `lease_unsupported` | The path returns a leased credential but the connection cannot manage leases |
| `passthrough_unavailable` | Passthrough is not enabled or not possible for this connection |
| `passthrough_scope_too_broad` | The backend would issue a token that can read more than this repository's grant |

Organization owners additionally see a detail line written by Gitea.

## Job view

The job view gains an "External secrets" list for jobs that declared references: secret name,
connection, path, key, version, outcome and reason. It never contains a value. Visible to everyone
who can view the job; the detail line only to owners of the organization.

## What the backend sees

Each job authenticates to the backend with a token signed by Gitea's Actions OIDC issuer
(`<AppURL>api/actions/oidc`, keys at `/jwks`). Backend administrators build trust and policy on
these claims:

| Claim | Example |
|-------|---------|
| `iss` | `https://gitea.example.com/api/actions/oidc` |
| `aud` | The connection's configured audience |
| `sub` | `repo:acme@7/billing@42:ref:refs/heads/main` |
| `repository_id`, `repository` | `42`, `acme/billing` |
| `repository_owner_id`, `repository_owner` | `7`, `acme` |
| `run_id`, `run_attempt`, `event_name`, `ref`, `job_workflow_ref` | As in job-requested ID tokens |

For AWS the session name is `gitea-<repository_id>-<run_id>-<job_id>`.
