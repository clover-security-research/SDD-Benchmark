# Data Model: Legal Hold and eDiscovery

The app stores workflow metadata in app-owned database tables, following the server's `Db/*Entity`, `QBMapper`, and migration conventions. Binary preserved content and completed export packages live in private app data; database rows contain opaque storage keys, never public URLs. All timestamps use the server's UTC database conventions.

## Entities

### Case (`legal_hold_cases`)

- `id`: generated primary key.
- `name`, `matter_number`, `description`: required case identity and context.
- `owner_uid`: current owner account UID.
- `status`: `open` or `closed`.
- `default_hold_type`: `notified` or `silent`.
- `created_at`, `updated_at`, `closed_at`: lifecycle timestamps; `closed_at` is nullable.
- Relationships: one owner; many members, custodian holds, searches, review tags, exports, destinations, and case log entries.
- Validation: only an open case can be changed; only the owner or an instance administrator can transfer ownership or close it. Closed cases remain readable to authorized users.

### Case member (`legal_hold_members`)

- `case_id`, `user_uid`, `added_by_uid`, `created_at`.
- Unique key: (`case_id`, `user_uid`).
- Relationship: belongs to one case and one local account, including guest accounts.
- Validation: only the case owner or an administrator manages membership. Owner membership is represented by `cases.owner_uid`, not duplicated as a regular member. Removing a custodian from the team does not implicitly remove their custodian hold.

### Custodian hold (`legal_hold_custodians`)

- `id`, `case_id`, `custodian_uid`, `hold_type`, `status`, `created_by_uid`, `created_at`, `released_by_uid`, `released_at`.
- Notice fields: `acknowledged_at`, `next_reminder_at`, `last_notice_at`; nullable where not applicable.
- Unique active relationship: one active row per (`case_id`, `custodian_uid`); preserve released rows for history.
- Validation: allow existing disabled accounts; select among all accounts by UID, display name, or email. Adding a custodian activates preservation in the same operation. The account is held while any case has an active custodian row.
- State transitions: `active` → `released`; hold type can change while active. Changing to `notified` sends a notice immediately; changing to `silent` clears future reminder scheduling.

### Preserved item (`legal_hold_preserved_items`)

- `id`, `custodian_uid`, `provider_id`, `provider_item_id`, `source_file_id` (nullable), `preserved_at`, `source_mtime` (nullable), `size`, `sha256`, `storage_key`, `state`.
- `state`: `available`, `cleanup_pending`, or `removed`.
- Relationships: one custodian; may be referenced by searches and item resolution. The active hold is derived from active custodian rows across all cases, not from an individual case.
- Validation: create a durable copy before destructive mutation. A copy is available only to a case team with an active hold for that custodian or authorized access to the retained case item. On the final hold release, set cleanup pending and remove the content during the next nightly cleanup. Keep non-content metadata only as long as needed for retained case references and logs.
- Storage: content bytes live in private `IAppData`; download/read goes through the ACL-checked application service.

### Search and provider run (`legal_hold_searches`, `legal_hold_search_runs`)

**Search** fields: `id`, `case_id`, `created_by_uid`, `name`, `definition_json`, `status`, `created_at`, `started_at`, `completed_at`, `deleted_at`.

**Provider run** fields: `id`, `search_id`, `custodian_uid`, `provider_id`, `status`, `incomplete_reason`, `started_at`, `completed_at`, `result_count`.

- Search status: `queued`, `running`, `completed`, `completed_with_incomplete_sources`, `failed`, or `deleted`.
- Provider run status: `queued`, `running`, `complete`, `unavailable`, `truncated`, or `failed`.
- Relationships: one search has provider runs and many result rows. A definition identifies selected custodians, providers, filters, and selected result properties.
- Validation: selected provider and filter properties must be advertised by the installed provider. Persist provider metadata as a search-time JSON snapshot; record per-custodian/provider unavailability or truncation and any safe reason returned by the provider.

### Search result (`legal_hold_results`)

- `id`, `search_id`, `provider_id`, `custodian_uid`, `provider_item_id`, `reference`, `metadata_json`, `found_at`.
- Unique key: (`search_id`, `provider_id`, `custodian_uid`, `provider_item_id`).
- `reference` is the canonical serialized form `provider:custodian:item`; each component is stored separately and RFC 3986 percent-encoded when serialized.
- Validation: one row per discovered item. Metadata captures only selected searchable properties and source properties at search time, not item content. A reference remains resolvable independently of the result set while the live item or an eligible preserved copy is available.

### Review tag and item review (`legal_hold_tag_definitions`, `legal_hold_item_tags`)

- Tag definition: `id`, `case_id` (nullable for standard tags), `name`, `color` (optional), `created_by_uid`, `created_at`.
- Item review: `id`, `case_id`, `provider_id`, `custodian_uid`, `provider_item_id`, `tag_id`, `set_by_uid`, `created_at`.
- Unique key: (`case_id`, `provider_id`, `custodian_uid`, `provider_item_id`, `tag_id`).
- Validation: case-specific tags belong to their case; applying/removing a tag requires case membership and an open case. Standard tag definitions are shared, but assignments remain case-scoped.

### Export and export item (`legal_hold_exports`, `legal_hold_export_items`)

**Export** fields: `id`, `case_id`, `created_by_uid`, `source_search_id` (nullable), `status`, `storage_key`, `item_count`, `created_at`, `completed_at`, `expires_at`, `downloaded_at`.

**Export item** fields: `id`, `export_id`, `ordinal`, `reference`, `status`, `error_code`, `error_message`, `sha256`, `size`, `archive_path`.

- Export status: `queued`, `running`, `completed`, `completed_with_unavailable_items`, `failed`, `expired`.
- Item status: `queued`, `included`, `unavailable`, `invalid`, `failed`.
- Validation: accept at most 50,000 submitted references. Preserve an outcome per input reference; never silently omit or substitute an invalid or unavailable item. Record the archive and load file in private app data. Default `expires_at` to 30 days after completion, using the configured instance retention.
- The generated package contains available native items, a CSV load file, and a CSV case log snapshot, as detailed in [the API contract](contracts/ocs-api.md).

### Delivery destination and delivery attempt (`legal_hold_destinations`, `legal_hold_deliveries`)

**Destination** fields: `id`, `case_id`, `name`, `type` (`webdav`, `s3`, `relativity`), `endpoint`, `credential_ciphertext`, `credential_format`, `private_endpoint_authorization_id` (nullable), `created_by_uid`, `created_at`, `updated_at`, `disabled_at`.

**Delivery** fields: `id`, `case_id`, `export_id`, `destination_id`, `status`, `attempt_count`, `next_attempt_at`, `started_at`, `completed_at`, `last_http_status`, `last_response_excerpt`, `last_error_code`.

- Delivery status: `queued`, `running`, `retrying`, `delivered`, `failed`, or `cancelled`.
- Validation: only approved destination types and configured credentials may be used. Credentials remain encrypted at rest and are never returned by the API. Apply outbound host/address policy to initial requests and each redirect; cap stored/displayed response excerpts at 4 KB. Retry transient failures with backoff for up to 24 hours.

### Case log entry (`legal_hold_case_log`)

- `id`, `case_id`, `actor_uid` (nullable for system actions), `action`, `subject_type`, `subject_id`, `created_at`, `details_json`.
- Append-only: application services add entries after successful actions; no update/delete endpoint exists. Keep values limited to what is needed to identify the action and subject; do not record item content or credentials.
- Required actions follow FR-028. Every export snapshots these entries as CSV. Required administrative actions also emit the instance audit events listed in FR-029.

### Instance settings and usage (`legal_hold_settings`, `legal_hold_usage`)

- Settings: singleton values for default hold type, notice template, pre/post-acknowledgement reminder intervals, export retention, delegated eDiscovery group IDs, and metrics opt-in.
- Usage: aggregate counters and durations by time period; no item references, content, or search terms. Store no usage rows until an administrator opts in.
- Validation: settings changes require instance administrator rights. When metrics are disabled, metric collection is a no-op.

## Cross-Entity Rules

1. Every case-scoped read, write, background action, item stream, and download first checks case membership or instance administrator access.
2. A case member can work on an open case; only its owner or an instance administrator can manage its team, transfer ownership, or close it.
3. Closing a case closes its active custodian holds and makes its workflow records read-only. Other open cases' active holds continue preserving the same account.
4. A held account's file evidence remains available until its final active hold is released. Cleanup is idempotent and runs by the next nightly cleanup after that release.
5. Case logs and closed case data are retained indefinitely. Export packages expire independently according to the configured package retention.
