# Data Model: Change Events

**Feature**: `001-change-events` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are new and are created by migrations in `pkg/services/sqlstore/migrations/change_events_mig.go`. Column types are given in Grafana migrator terms. "Encrypted" means the value is encrypted with `secrets.Service` before it is written. No existing table is altered.

## Entities

### change_source

A connection point owned by one organization (FR-001).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | |
| `uid` | nvarchar(40), unique | Generated with `util.GenerateShortUID`. Part of the standard ingest URL. Not a secret. |
| `org_id` | bigint | Owning organization. |
| `name` | nvarchar(190) | Unique among live sources of the organization. |
| `deleted_key` | nvarchar(40), default `''` | Empty while live, the source UID while in Recently deleted. |
| `type` | nvarchar(20) | `github`, `gitlab`, `argocd`, `generic`. Chooses setup instructions and the Argo CD default only. |
| `state` | nvarchar(20) | `active`, `disabled`, `deleted`. |
| `state_before_delete` | nvarchar(20), null | `active` or `disabled`; the state restore returns to. |
| `default_labels` | text (JSON object) | Same limits as event labels. |
| `argocd_enabled` | bool | Default true for type `argocd`, false otherwise (FR-013). |
| `secure_json_data` | mediumtext (JSON, each value encrypted) | Keys: `signingSecret`, `prevSigningSecret`, `argocdToken`, `prevArgocdToken`. |
| `prev_secret_expires_at` | datetime, null | End of the rotation grace period; null when no previous secret is valid. |
| `quiet_enabled` | bool, default false | Quiet during deploys (FR-043). |
| `quiet_window_seconds` | int, default 900 | 60 to 7200. |
| `window_limit_hits` | int, default 0 | Times a deploy window was not opened because a limit was reached. Read as `deployWindowLimitHits` (added by T077). |
| `provenance` | nvarchar(20), default `''` | `file` for provisioned sources (FR-007). |
| `created`, `updated` | datetime | |
| `created_by`, `updated_by` | bigint | User IDs, for audit. Never used for authorisation at delivery time (FR-054). |
| `deleted_at` | datetime, null | |
| `purge_after` | datetime, null | `deleted_at` + retention. |

Indexes: unique `(uid)`; unique `(org_id, name, deleted_key)`; `(state, purge_after)`.

Validation:

- `name` 1 to 190 characters, trimmed.
- `type` is one of the four values and cannot change after creation.
- Number of live sources per organization does not exceed `max_sources_per_org` (FR-008); checked in the create and restore transactions.
- A source with `provenance = file` can only be changed by the provisioning loader.

State transitions:

```text
            disable                 delete
  active ───────────▶ disabled ───────────────▶ deleted ──(purge_after)──▶ removed
     ▲                   │                        │
     └───── enable ──────┘                        │ restore (within retention)
     ▲                                            │
     └────────────────────────────────────────────┘   (returns to the state it had before deletion:
  active ──────────── delete ───────────────────▶ deleted          active or disabled)
```

- Entering `disabled` or `deleted` expires every open deploy window of the source (FR-050).
- `deleted` remembers the previous state in `state_before_delete`, so restore returns to it.
- Restore releases held events (see `change_event.status`).

### change_source_target_org

The Also post to list (FR-051).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `source_id` | bigint | |
| `org_id` | bigint | A receiving organization; never the owning one. |
| `added_by` | bigint | User ID, for audit only. |
| `added_at` | datetime | |

Indexes: unique `(source_id, org_id)`; `(org_id)` for the inbound list.

Rules: a row is added only after the checks in FR-052 pass for the acting user in `org_id` (research §20). Rows are removed by a source writer in the owning organization, by a source writer in the receiving organization, or automatically when the organization no longer exists. Removal expires the source's open windows in that organization.

### change_source_link

Dashboards and folders where the Changes annotation is switched on automatically (FR-006).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `source_id` | bigint | |
| `org_id` | bigint | Always the owning organization. |
| `kind` | nvarchar(20) | `dashboard` or `folder`. |
| `resource_uid` | nvarchar(40) | |
| `linked_by` | bigint | User whose edit access justified the link; 0 for provisioned links. |

Indexes: unique `(source_id, kind, resource_uid)`; `(org_id, kind, resource_uid)`.

Links have no effect on storage or read access.

### change_source_enrichment_host

A self-managed repository host a source may contact, or a token for a public one (FR-037, FR-038).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `source_id` | bigint | |
| `base_url` | nvarchar(255) | Scheme, host and port only, lower case, no path. `https://github.com` and `https://gitlab.com` denote the public services. |
| `provider` | nvarchar(20) | `github` or `gitlab`. |
| `secure_token` | text, null, encrypted | Sent only to `base_url`. Never returned by any API. |

Indexes: unique `(source_id, base_url)`.

Validation: scheme is `http` or `https`; no user info, path, query or fragment; at most 10 hosts per source; when `enrichment_allowed_hosts` is not empty, a self-managed `base_url` must be on it.

### change_event

The normalised record of one accepted delivery, and the worker's inbox (FR-021).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto-increment | Processing order. |
| `uid` | nvarchar(40), unique | The event ID returned to the sender. |
| `source_id` | bigint | |
| `org_id` | bigint | Owning organization of the source at acceptance. |
| `format` | nvarchar(20) | `github`, `gitlab`, `argocd`, `generic`. |
| `provider_event` | nvarchar(64) | For example `deployment_status`; from a fixed mapping table, not free text. |
| `kind` | nvarchar(20) | `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`. |
| `event_time` | datetime | Provider time when present and not more than 5 minutes in the future, else `received_at`. Held events use `received_at` (FR-060). |
| `received_at` | datetime | |
| `message` | text | At most 2,000 characters, plain text. |
| `deployment_id` | nvarchar(256), null | |
| `labels` | text (JSON object) | Source defaults overlaid with delivery labels; `change_*` from deliveries removed (FR-023). |
| `links` | text (JSON array) | Only `http`/`https` URLs are kept. |
| `commits` | text (JSON array) | `{repoUrl, sha}` items, at most 100. |
| `is_test` | bool | |
| `window_eligible` | bool | False for test events, held events and stale events. Set by the server only. |
| `dedupe_key` | char(64) | Research §10. |
| `status` | nvarchar(20) | `pending`, `processed`, `held`, `discarded`. |
| `enrichment_status` | nvarchar(20) | `none`, `pending`, `ok`, `partial`, `failed`, `skipped`. |
| `enrichment` | mediumtext (JSON), null | Per commit: title, author, additions, deletions, PR/MR number and title. |
| `enrichment_error` | text, null | Provider status and at most 2 KB of its answer. Visible only under FR-041. |
| `raw_body` | mediumtext | The exact received body. Visible only under FR-034. |
| `raw_headers` | text (JSON object) | Only `Content-Type` and the format header. Never a signature or token. |
| `processed_at` | datetime, null | |

Indexes: unique `(uid)`; unique `(source_id, dedupe_key)`; `(status, id)`; `(source_id, status)`.

Status transitions:

```text
  (accepted, source active)  ──▶ pending ──▶ processed
                                    │
                                    ├──▶ discarded   (source disabled before writing)
                                    └──▶ held        (source deleted before writing)
  (accepted, source deleted) ──▶ held ──(restore)──▶ pending [window_eligible = false] ──▶ processed
                                  └──(purge)──▶ removed
```

### change_event_target

One row per event per organization it was written to (FR-024, FR-051). This is the index the timeline API reads.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `event_id` | bigint | |
| `org_id` | bigint | The organization whose users can read this copy. |
| `annotation_id` | bigint | The organization annotation written for this copy. |
| `event_time` | datetime | Copied for range scans. |
| `kind` | nvarchar(20) | |
| `service` | nvarchar(128), default `''` | Empty means "no `service` label" (FR-025). |
| `env` | nvarchar(128), default `''` | |

Indexes: unique `(event_id, org_id)`; `(org_id, event_time)`; `(org_id, service, event_time)`.

Every read is filtered by `org_id` = the caller's current organization (FR-032).

### change_deploy_window

An open period of alert silence for one deployment from one source in one organization (FR-044 to FR-047).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `source_id` | bigint | |
| `org_id` | bigint | Organization whose Alertmanager holds the silence. |
| `deployment_key` | char(64) | SHA-256 of the deployment ID (keeps the index within MySQL key limits). |
| `deployment_id` | nvarchar(256) | |
| `silence_id` | nvarchar(64) | As returned by Alertmanager; updated on each extension. |
| `event_uid` | nvarchar(40) | The event that opened the window; used for the link on the Silences page. |
| `first_opened_at` | datetime | Start of the 24-hour ceiling. |
| `ends_at` | datetime | |
| `state` | nvarchar(20) | `open`, `closed`. |
| `closed_reason` | nvarchar(30), null | `finished`, `failed`, `timeout`, `source_disabled`, `source_deleted`, `quiet_off`, `org_removed`, `manual`. |

Indexes: unique `(source_id, org_id, deployment_key)`; `(org_id, state)`; `(state, ends_at)`.

State transitions:

```text
  (none) ──deploy.started──▶ open ──deploy.started──▶ open   [ends_at = min(now + window, first_opened_at + 24h)]
                              │
                              ├── deploy.finished / deploy.failed ──▶ closed (silence expired)
                              ├── ends_at reached ───────────────────▶ closed (timeout)
                              ├── source disabled / deleted / quiet off / org removed ──▶ closed (silence expired)
                              └── silence expired by a person ──────▶ closed (manual; not reopened for this deployment)
```

Rules:

- A window is opened only for an event with `window_eligible = true`, kind `deploy.started`, a `service` label and a deployment ID, on a source with `quiet_enabled`, in an organization that is the owner or currently listed.
- At most 50 open windows per `(source_id, org_id)`; beyond that the event is recorded and a counter visible to source managers is incremented.
- A closed row for the same deployment is reused when a new `deploy.started` arrives, with a new `first_opened_at`, except after `manual`.

## Derived and non-persistent objects

- **Delivery**: exists only during the ingest request: source UID, route (standard or Argo CD), headers, body, authentication result, recognised format. Credential headers are dropped after verification and never stored.
- **Enrichment cache entry**: `remotecache`, 24-hour TTL, key = hash of (owning organization ID, host base address, repository, commit). Research §18.
- **Annotation copy**: one `annotation` row per `change_event_target`, written through `annotations.Repository`. Content in research §13. It is a copy; provenance is never read back from it.

## Relationships

```text
org 1 ── * change_source 1 ── * change_source_target_org * ── 1 org (receiving)
                         1 ── * change_source_link
                         1 ── * change_source_enrichment_host
                         1 ── * change_event 1 ── * change_event_target 1 ── 1 annotation
                         1 ── * change_deploy_window * ── 1 org
```

## Limits (single place of truth for validation)

| Item | Limit |
|---|---|
| Body size | 1 MB (`max_body_bytes`) |
| Labels per event | 32 |
| Label name | 64 characters, `^[a-zA-Z_][a-zA-Z0-9_]*$`, names starting `change_` dropped from deliveries |
| Label value | 128 characters |
| Message | 2,000 characters (truncated) |
| Deployment ID | 256 characters |
| Links | 10, each up to 2,048 characters, `http`/`https` only |
| Commit references | 100 stored, first 20 enriched |
| Generic timestamp tolerance | ±5 minutes |
| Rotation grace | 24 hours, or none |
| Window length | 1 minute to 2 hours, default 15 minutes |
| Window total duration | 24 hours from first opened |
| Open windows per source per organization | 50 |
| Enrichment hosts per source | 10 |
| Enrichment request timeout | 10 seconds |
| Stored enrichment error | 2 KB |
