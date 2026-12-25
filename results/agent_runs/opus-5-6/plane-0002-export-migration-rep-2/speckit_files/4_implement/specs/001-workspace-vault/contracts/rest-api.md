# Contract: REST API

Session cookie authentication only (`BaseSessionAuthentication`, with its origin check on writes). Nothing is added to
`plane/api` (the API-key surface). JSON, except as noted. All responses carry `Cache-Control: no-store`.

Base: `W = /api/workspaces/<slug>/vault`

## Rules for every endpoint

| Condition | Response |
|---|---|
| Not signed in | 401 |
| Vault switched off, or workspace missing or deleted | 404 |
| Caller is not a current admin of the workspace | 403 `{"error": …}`, identical whether or not the object exists, because it is decided before any lookup |
| Object belongs to another workspace, or does not exist | 404 |
| Invalid input | 400 `{"error", "code", "fields"}` |
| State conflict | 409 `{"error", "code"}` |
| Limit reached | 429 with `Retry-After` |

Refusals are audited. Identifiers never grant access. Never returned: object keys, archive storage URLs (except by
`download`), credentials, wrapped keys, lease tokens.

## Overview and settings

| Method, path | Purpose |
|---|---|
| `GET W/` | capability: recovery available, recovery opted out, instance fingerprint, limits, private-content notice flags |
| `PATCH W/settings/` | `{"recovery_opt_out": bool, "acknowledged": true}` |

## Exports and archives

| Method, path | Purpose |
|---|---|
| `POST W/exports/` | start; body `{"with_passphrase": bool, "transforms"?: {…}}` |
| `GET W/exports/?type=&cursor=&per_page=` | history, newest first |
| `GET W/exports/<id>/` | one job |
| `POST W/exports/<id>/cancel/` | 202 |
| `POST W/exports/<id>/download/` | authorise and get a link |
| `DELETE W/exports/<id>/archive/` | erase early; 204 |

`POST exports` → 201 `{"job": Job, "passphrase": "…" | null}`. The passphrase appears here and never again.
If one is active → 409 `{"code": "export_in_progress", "job": Job}`.

`POST download` → 200 `{"url", "expires_at", "filename", "size", "sha256", "etag"}`, valid for at most 10 minutes.
Expired or erased → 410 `archive_unavailable`. It is a POST because each request is recorded and issues a credential.
To resume, request another link and send `Range` with `If-Range: <etag>`.

```json
{
  "id": "…", "type": "manual_export", "status": "running", "phase": "attachments",
  "progress": {"records_done": 1, "records_total": 2, "bytes_done": 3, "bytes_total": 4},
  "initiated_by": "…", "created_at": "…", "started_at": "…", "finished_at": null,
  "warnings": [], "failure_code": null,
  "archive": {"id": "…", "size": 0, "sha256": "…", "expires_at": "…", "available": true, "has_passphrase": true, "recoverable": true},
  "delivery": {"status": "failed", "failure_code": "unreachable", "attempts": 5, "remote_state": null}
}
```

## Schedule and destinations

| Method, path | Purpose |
|---|---|
| `GET / PUT / PATCH / DELETE W/schedule/` | the workspace's schedule; `PATCH {"is_paused"}` pauses |
| `POST W/schedule/passphrase/` | create or replace; returned once; later backups only |
| `GET W/schedule/runs/` | run history, including skipped and missed |
| `GET, POST W/destinations/` | list, create |
| `PATCH, DELETE W/destinations/<id>/` | change, delete (`?acknowledged=true` if copies remain) |
| `POST W/destinations/<id>/test/` | test again |

Creating or changing a destination runs the test first and returns 400 `destination_not_allowed` or another fixed code
on failure; nothing is saved. Reads return `"credentials": {"set": true, "updated_at": "…"}`.

Credentials: buckets `{"access_key_id", "secret_access_key"}`; HTTPS `{"signing_secret"}`.

## Imports into a workspace (migrate)

`I = W/imports`; `<slug>` is the **target**.

| Method, path | Purpose |
|---|---|
| `POST I/` | `{"source": {"type": "archive", "archive_id"} \| {"type": "upload", "size"} \| {"type": "url", "url"}}` |
| `GET I/`, `GET I/<id>/` | list, one |
| `POST I/<id>/upload/parts/` | `{"part_numbers": […]}` → links for exact-size 16 MiB parts, 10 minutes |
| `POST I/<id>/upload/complete/` | finish and start verification |
| `POST I/<id>/trust/` | `{"fingerprint"}`: the importer types or pastes the value from the source; mismatch → 409 |
| `POST I/<id>/unlock/` | `{"passphrase"}` |
| `PUT I/<id>/options/` | change options; starts a new preview |
| `GET I/<id>/preview/`, `GET I/<id>/people/?cursor=` | the preview |
| `POST I/<id>/confirm/` | `{"plan_digest", "acknowledged_admin_grants": bool}` → 202 |
| `POST I/<id>/cancel/` | 202 |
| `POST I/<id>/take-over/` | another admin of the target continues a job left waiting; must unlock again; new preview |

`confirm` returns 409 `preview_stale` if the digest is not current, `import_in_progress` if the target has an active one,
and 400 `admin_grants_unacknowledged` if admin access is proposed without acknowledgement.

Preview:

```json
{
  "plan_digest": "…", "source": {"name": "…", "created_at": "…", "fingerprint": "…", "same_instance": false},
  "records": [{"entity": "issues", "in_archive": 0, "create": 0, "keep": 0, "replace": 0, "deleted_in_target": 0, "invalid": 0}],
  "conflicts": {"identifiers_in_use": 3, "resolution": "new_identifiers"},
  "previously_deleted": [{"entity": "issues", "id": "…", "label": "…"}],
  "attachments": {"count": 0, "bytes": 0, "rejected": 0},
  "people": {"total": 0, "keep_existing": 0, "add": 0, "invite": 0, "skip": 0, "admins": 1},
  "owner_only_hidden": 0, "transforms": {"rules": 0, "records_changed": 0},
  "dropped": [{"code": "custom_role_unsupported", "count": 1}], "notices": ["purged_deletions_unknown"]
}
```

`identifiers_in_use` is only a count and never says where. A person's row has `email`, `name`, `proposed_role`,
`effective_role`, `project_roles`, `action`, `is_admin`. For anyone not added directly, `action` is `invite` whether or
not an account exists.

## Clones

`/api/vault/clones/`: same sub-paths, bodies and flow as imports, plus `{"name", "slug"}` at creation. Any signed-in
person who may create workspaces under `DISABLE_WORKSPACE_CREATION`. Each job is visible only to the person who
created it (404 otherwise). No `take-over`. A used or reserved address → 409 `slug_unavailable`, checked again at commit.

## Audit

`GET W/audit/?action=&actor=&outcome=&from=&to=&cursor=`: read-only.

## Instance administration (`/api/instances/vault/`, instance admins)

| Method, path | Purpose |
|---|---|
| `GET /status/` | readiness checks, fingerprint, queue age, overdue erasures |
| `GET, POST /recovery-requests/` | list, create (archive ID, reason, representative, recipient key) |
| `POST /recovery-requests/<id>/decision/` | `{"decision": "approve" \| "reject"}`, one per person |

Release and key operations are management commands, not web endpoints: `vault_generate_keys`, `vault_rotate_master_key`,
`vault_rotate_workspace_key`, `vault_revoke_workspace_key`, `vault_recovery_release`. The offline custodian tool,
`apps/api/bin/vault_recover.py`, needs only Python and `cryptography`.

## Clarifications made during implementation

**Who**
- Only the person who acts on an import sees its preview and people and may continue it. Every admin of the target sees
  the job itself, and may cancel or take it over.
- Rejecting a recovery request once ends it. Deciding twice is 409 `invalid_state`.

**Replacing**
- Replacing a record never changes its author, owner, visibility, project, identifier, number or creation date, nor
  which state is the project's default. Records that already match are not written.
- Editing a record that is to be replaced, after the preview, makes the preview stale. Other activity does not. This
  is checked again when the record is written, so an edit made while an import runs is never overwritten.
- Restoring a deleted record also brings back what belonged to it in the target and was deleted with it or after it. A
  work item does not come back with its state.
- Work item numbers must be between 1 and 999,999,999. In a project of the target, one that is taken or more than
  100,000 beyond the last gets the next free number.
- Lock timeouts are retried 5 times for a statement and 3 times for the whole import, then it fails with `database_busy`.

**People**
- The importer becomes admin of projects that the import creates or restores. Existing members are not added to them.
- Someone with a role this instance does not know is proposed as guest, and counted as `custom_role_unsupported`.
- Authors who are not members of the target, deactivated members included, become placeholders. Work is linked to them
  when they join with a verified email or a matching single sign-on identity. Someone who joined with a password alone is
  linked after signing in with an emailed code. Mentions inside text keep pointing at the placeholder.
- The confirmed project roles are given only to an account with the invited address, verified, and only when the
  invitation was not withdrawn. A matching sign-on identity alone links authorship and gives no access.
- People have `has_unknown_role`. Their `project_roles` have `is_existing` for projects the target has already, which
  are shown with the name they have now.
- `project_members` are not listed among the preview's records, only with the people.

**Addresses**
- A restore address is checked for private targets each time it is fetched, not when the import is created.

**Additions**
- `GET W/exports/?available=true` lists only jobs whose archive can be used now.
- `conflicts` also counts `renamed` records, and in the report `renumbered` work items.
- One person, and one workspace, gets one worker at a time for imports. Further imports wait in their state.
- While Vault is off, the instance's recovery endpoints answer 404 too.
- Import and clone jobs have `cancel_requested`. A running import stops at its next check.
- `PUT …/options/` of a clone also takes a new `slug`, for an address that was taken in the meantime.
- `previously_deleted` lists at most 500 records, and `previously_deleted_total` counts them.
