# Data Model: Change Events

All tables created by migrations in `pkg/services/sqlstore/migrations/change_events_mig.go`. Secret columns hold `secrets.Service` ciphertext.

## change_source

| Column | Type | Notes |
|---|---|---|
| id | bigint PK autoinc | |
| uid | varchar(40) | unique; short public id used in URL |
| org_id | bigint | owner org; unique (org_id, name) among non-deleted rows |
| name | varchar(190) | |
| type | varchar(20) | `github`,`gitlab`,`argocd`,`generic` |
| default_labels | text (JSON map) | validated, no `change_` keys |
| linked_dashboard_uids / linked_folder_uids | text (JSON arrays) | missing refs ignored |
| secret_enc, previous_secret_enc | blob | encrypted signing secrets |
| previous_secret_expires_at | datetime null | now+24h on rotation |
| ingest_token_enc | blob | 256-bit token, shown in ingest URL to source readers |
| enrichment_token_enc | blob null | |
| enrichment_token_host | varchar(255) null | host the token may be sent to |
| approved_hosts | text (JSON list of `scheme://host[:port]`) | FR-024 |
| accept_argocd | bool | forced true for type argocd |
| quiet_enabled | bool default false | |
| quiet_window_seconds | int default 900 | 60..7200 |
| target_org_ids | text (JSON int list) | "Also post to" |
| state | varchar(10) | `active`,`disabled`,`deleted` |
| deleted_at | datetime null | |
| provisioned | bool | |
| created_by, updated_by | bigint | audit only; not used for authorisation at ingest |
| created, updated | datetime | |

Validation: name 1–190 chars; ≤ 20 default labels, name `^[a-zA-Z_][a-zA-Z0-9_]*$`, not prefixed `change_`, value ≤ 200 chars; window ≤ 7200 s; source count per org ≤ `max_sources_per_org` (0 unlimited); approved hosts must parse as http(s) host[:port].

State transitions: `active ⇄ disabled`; `active|disabled → deleted`; `deleted → active` (restore, within retention); `deleted → purged` after retention. Entering `disabled`/`deleted` ends open deploy windows.

## change_event_delivery (queue)

id, org_id (source org), source_uid, format, status (`queued|processing|done|failed`), received_at, lease_until, attempts, event_id (pre-allocated UID), headers (JSON, allow-listed), body (blob). Index on (status, received_at). Done rows pruned after 24 h.

## Change event (stored as annotation in each target org)

Annotation fields: `org_id`, `dashboard_id=0`, `epoch`/`epoch_end` = event time, `text` = message, `tags`, `data` JSON:

```
{ "kind": "deploy.started", "deploymentId": "...", "format": "github",
  "sourceUid": "...", "sourceName": "...", "receivedAt": 0,
  "labels": {"service": "...", "env": "..."},
  "links": [{"title": "", "url": ""}],
  "commits": [{"sha": "", "repoUrl": "", "enrichment": {"title": "", "author": "", "additions": 0, "deletions": 0, "prNumber": 0, "prTitle": "", "error": {"status": 0, "reason": ""}}}],
  "deployedBy": "" }
```

Tags: `change`, `change_kind:<kind>`, `change_source:<uid>`, and `<label>:<value>` for each label. Kinds: `deploy.started|deploy.finished|deploy.failed|rollback|config.change|flag.change|custom`. Labels = source defaults overlaid by delivery labels; `change_*` delivery labels dropped. Raw body is **not** in `data`.

## change_event_raw

org_id, annotation_id (PK together), source_uid, body (blob), content_type, created. Returned only to `changeevents.sources:read`. Removed when the source is purged.

## change_deploy_window

| Column | Notes |
|---|---|
| id PK | |
| org_id, source_uid, deployment_id | unique together |
| silence_id | Alertmanager silence ID in that org |
| started_at, expires_at, max_expires_at | `max_expires_at = started_at + 12h` |
| state | `open`,`closed` |
| event_annotation_id | for the silence comment link |

Transitions: start→open; repeated start→extend `expires_at=min(now+window,max_expires_at)`; finished/failed→closed (silence expired); source disable/delete/quiet-off→closed; reaper closes windows past `expires_at`. Finish without an open window is a no-op.

## Enrichment cache

In-process, key `(host, repo, sha)`, TTL 24 h; value = enrichment result or safe error (shorter TTL for errors: 5 min).
