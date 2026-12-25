# Data Model: Support Center

## Support bundle (KV JSON, existing store, additive)
| Field | Type | Notes |
|---|---|---|
| uid, state, creator, createdAt, expiresAt, tarBytes | existing | unchanged |
| orgId | int64 | 0 for legacy/instance bundles |
| scope | `org` \| `instance` | absent ⇒ `instance` (FR-009) |
| collectors | []string | requested collectors (FR-002) |
| recipeRunUid | string? | originating run |
| replica | string | hostname of builder |
| encrypted | bool | derived from config at completion; viewer/share disabled |

Validation: org-scoped create forces `orgId = caller org`, `scope=org`; collectors must have `scope=org`; always-included collectors are appended. Instance scope requires Grafana Admin.

## Collector (in-memory registry)
Adds `scope` (`org`|`instance`) and `always` (bool) to the existing `IncludedByDefault`/`Default`. `Fn` receives a `CollectorInput{OrgID, Scope, Endpoints, DataSourceUIDs}` through context.

## Share link — table `support_share_link`
`id` PK, `bundle_uid`, `org_id`, `token_hash` (unique, SHA-256 hex), `label` (≤64), `created_by`, `created_at`, `expires_at` (= created + ttl, immutable), `revoked_at` null, `download_count`, `last_download_at` null.
Rules: ≤3 rows with `revoked_at IS NULL AND expires_at > now` per bundle (checked in a transaction); active ⇔ not revoked, not expired, bundle exists and complete. Bundle delete revokes all.

## Trusted publisher — table `support_trusted_publisher`
`id`, `org_id` (0 = instance via config, not stored), `key_id` (16 hex), `display_name`, `public_key` (base64 ed25519), `created_by`, `created_at`. Unique (`key_id`) across all org rows; additionally rejected when equal to a built-in/instance key id (FR-029, US5-3). Type derived: built-in (code), instance (config), org (row).

## Recipe (document, not stored as-is)
`version`, `title`, `publisherKeyId`, `expiresAt`, `steps[]`, `signature`.
Steps: `log_level{logger, level∈debug|info|warn|error|trace, minutes 1–1440}`, `endpoint{url}`, `collector{uid}`, `bundle{afterMinutes ≥0, collectors[], share bool}`. Unknown type/params ⇒ whole recipe refused.

## Recipe run — table `support_recipe_run`
`uid` PK, `org_id`, `scope`, `recipe_json`, `publisher_key_id`, `publisher_type`, `applied_by`, `applied_at`, `state` (`active`|`completed`|`stopped`|`failed`), `bundle_uid` null, `share_link_label` null, `steps_state` JSON (per-step due time/status incl. `late`), `extra_endpoints` JSON, `extra_collectors` JSON.
Transitions: active → completed (all steps done) | stopped (Stop now) | failed.

## Log-level override — table `support_log_override`
`id`, `run_uid`, `logger`, `level`, `previous_level`, `applied_at`, `expires_at`. Row removed on expiry/stop; replicas reconcile every 5 s. Effective level per logger = latest unexpired row, else configured level.

## Relationships
Org 1—* Bundle; Bundle 1—* Share link; Org 1—* Publisher; Org/Instance 1—* Recipe run; Recipe run 1—* Override, 0..1 Bundle.
