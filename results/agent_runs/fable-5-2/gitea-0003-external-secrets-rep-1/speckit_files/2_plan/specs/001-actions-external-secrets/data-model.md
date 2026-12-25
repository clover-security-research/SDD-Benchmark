# Data Model: External Secret Backends & Rotation for Actions

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Five new tables, all in `models/secret`, created by one migration. No existing table changes. Secret values, backend tokens and session credentials are never stored.

## SecretBackendConnection (`secret_backend_connection`)

An organization's link to one backend.

| Field | Type | Notes |
|---|---|---|
| ID | int64 | primary key |
| OwnerID | int64 | organization; `UNIQUE(owner_name)`, indexed |
| Name | string | `UNIQUE(owner_name)`; lower-case `[a-z0-9][a-z0-9_-]*`, at most 64 characters |
| Type | string | `vault` or `aws-secrets-manager`; fixed after creation |
| Address | string | backend URL |
| Config | JSON | type-specific options, none secret (below) |
| Credential | long text | encrypted with `SECRET_KEY` like stored secrets; never returned |
| CheckStatus | string | `ok`, `unreachable`, `blocked_by_policy`, `credential_rejected`, `misconfigured`, or empty before the first check |
| CheckedUnix | timestamp | time of the last check |
| CreatedUnix / UpdatedUnix | timestamp | |

Config by type:

| Type | Options | Credential |
|---|---|---|
| `vault` | `namespace` (optional), `jwt_mount` (default `jwt`), `jwt_role`, `audience` (default: the address), `approle_mount` (default `approle`), `approle_role_id` | AppRole `secret_id` |
| `aws-secrets-manager` | `region`, `role_arn`, `access_key_id`, `sts_address` (optional) | secret access key |

Rules:

- Create and every change run the save validation of research R6 and the egress pre-check of R7. A failure rejects the save.
- Changing `Address` or `sts_address` requires the credential in the same request (FR-004).
- Deleting a connection revokes its active leases, then deletes its grants and lease rows (FR-024). Events keep the connection name.
- Deleting the organization deletes its connections the same way.

## SecretBackendGrant (`secret_backend_grant`)

One entry of a connection's usage policy.

| Field | Type | Notes |
|---|---|---|
| ID | int64 | primary key |
| ConnectionID | int64 | indexed |
| AllRepos | bool | true: every repository the organization owns |
| Paths | JSON list of strings | path prefixes, at least one, each valid per research R8 |
| CreatedUnix / UpdatedUnix | timestamp | |

## SecretBackendGrantRepo (`secret_backend_grant_repo`)

The repositories of a grant with `AllRepos` false.

| Field | Type | Notes |
|---|---|---|
| ID | int64 | primary key |
| GrantID | int64 | `UNIQUE(grant_repo)` |
| RepoID | int64 | `UNIQUE(grant_repo)`, indexed |
| ConnectionID | int64 | indexed; lets one query find a repository's grants on a connection |

Rules:

- A selected repository must be owned by the connection's organization when the grant is saved.
- Rows are deleted when the repository is deleted or transferred to another owner.
- Allowed prefixes of repository R on connection C: the union of `Paths` over grants of C with `AllRepos` or a row for R, provided R's owner is C's owner. No grant means no access (FR-008).
- Removing a grant, or a repository from a grant, revokes the active leases of the affected repositories on that connection that the remaining grants no longer cover.

## SecretBackendLease (`secret_backend_lease`)

A backend token Gitea keeps alive for one running job because the job holds leased credentials. Only Vault creates rows in 1.29.

| Field | Type | Notes |
|---|---|---|
| ID | int64 | primary key |
| ConnectionID | int64 | indexed |
| RepoID | int64 | indexed |
| RunID | int64 | |
| JobID | int64 | `UNIQUE`; one token per job |
| Accessor | string | Vault token accessor; cannot authenticate |
| LeaseIDs | JSON list of strings | leases to renew |
| ExpiresUnix | timestamp | when the token ends without another renewal |
| CreatedUnix | timestamp | |

State transitions:

```text
(job resolves a leased value) -> active
active -> active      renewed each minute while the job is not done
active -> (deleted)   revoked: job done, grant removed, connection deleted, or task released undelivered
active -> (deleted)   ExpiresUnix passed after revocation could not be delivered
```

The row is inserted before the values are returned to the runner.

## SecretBackendEvent (`secret_backend_event`)

One attempt to resolve one reference (FR-028).

| Field | Type | Notes |
|---|---|---|
| ID | int64 | primary key |
| OwnerID | int64 | owner of the run's repository; indexed with CreatedUnix |
| RepoID | int64 | indexed |
| RunID | int64 | indexed; rows are deleted with the run |
| RunAttemptID | int64 | |
| JobID | int64 | indexed |
| ConnectionID | int64 | 0 when the name matched no connection available to the repository |
| ConnectionName | string | as written in the workflow |
| SecretName | string | the declared name |
| Path | string | after expressions are filled in; the unevaluated text if evaluation failed |
| Key | string | |
| Outcome | string | below |
| Leased | bool | the value came with a lease |
| CreatedUnix | timestamp | |

Outcomes:

| Outcome | Meaning | Backend called |
|---|---|---|
| `resolved` | value delivered | yes |
| `feature_disabled` | instance setting is off | no |
| `untrusted_run` | run is one that stored secrets are withheld from | no |
| `not_passed` | called workflow whose caller chain did not use `secrets: inherit` | no |
| `not_available` | connection not granted, of another organization, or nonexistent (one message for all three) | no |
| `path_not_granted` | connection granted, path outside the granted prefixes | no |
| `invalid_reference` | malformed path, expression error, or name collision | no |
| `not_attempted` | another reference of the job was denied first | no |
| `backend_denied` | the backend refused the identity or the read | yes |
| `not_found` | path or key missing | yes |
| `backend_unavailable` | unreachable, blocked by the egress policy, redirect, or unexpected response | attempted |
| `timeout` | the job's resolution deadline passed | attempted |

All references of a job are authorized before the first backend call; if any is denied, none is read.

## Not stored

- **Reference**: exists only in the workflow, parsed from the job's `external-secrets` key ([contracts/workflow-syntax.md](contracts/workflow-syntax.md)).
- **Resolved values, Vault job tokens, AWS session credentials**: memory only, for the duration of the request (FR-017).
- **Job summary**: written to the existing `action_run_job_summary` table as markdown, without values (FR-029).
- **Audit entries**: written to the existing audit log (FR-030).
