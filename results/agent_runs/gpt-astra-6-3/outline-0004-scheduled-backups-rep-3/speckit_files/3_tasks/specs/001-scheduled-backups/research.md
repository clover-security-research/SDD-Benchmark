# Phase 0 research

## Scheduling and delivery
**Decision.** Extend TaskInterval and staggerWindows in server/queues/tasks/base/CronTask.ts with an unstaggered five-minute interval. Register startup and recurring dispatch in server/services/cron.ts and equivalent protected hosted dispatch in server/routes/api/cron. Use PostgreSQL for claims and Bull for execution.

**Rationale.** Existing hour/day loops cannot meet FR-13. Indexed partition scans, transactional occurrence claims and replay of pending work tolerate duplicate ticks and Redis outages. Only User supplies a timezone today. Add an admin-set workspace IANA zone defaulting to UTC. Use cached Intl.DateTimeFormat to resolve local calendar slots to UTC, testing both offsets around a transition. For nonexistent slots advance to the transition instant, for ambiguous slots choose the earlier instant. Advance by local calendar slots and coalesce equal instants.

**Alternatives considered.** Per-user clocks change with personnel. Fixed UTC intervals drift across DST. External schedulers complicate self-hosting.

## Storage and trust
**Decision.** Build a separate AWS SDK v3 S3 client factory. Require explicit encrypted pairs or an operator-bound customer credential provider scoped to team and approved endpoint. Support isolated customer environment, instance role and workload identity sources only when explicitly assigned. Use server/models/decorators/Encrypted.ts for protected values and a separate persistent random team signing key.

**Rationale.** server/storage/files/S3Storage.ts serves application files. Its configuration and implicit credential chain cannot establish customer ownership. Validate scheme, port, host and all resolved addresses against operator rules, pin approved addresses on each connection including virtual bucket hosts, preserve TLS hostname checks and disable redirects and endpoint discovery. Deny metadata and link-local targets. Private ranges and HTTP each need explicit grants. Reject application storage targets and application principals. Bind credential authorization to endpoint and identity revision.

**Alternatives considered.** Blind SDK defaults, URL-only validation and shared server signing keys break isolation. Prefix lists alone cannot prove retention ownership. Require conditional creation and version-specific or conditional deletion, failing safely on unsupported operations.

## Export and restore
**Decision.** Extract the serializer from server/queues/tasks/ExportJSONTask.ts. Introduce additive v2 for both export paths while retaining v1 reads in JSONAPIImportTask. Share its mapping logic for new copies. Use a distinct command based on server/commands/documentRestorer.ts for in-place changes.

**Rationale.** The checkout emits exportVersion 1 despite the v2 requirement. Its collection JSON already contains document URL identifiers and attachment maps. New-ID import cannot preserve live references. Extend server/utils/ZipHelper.ts to charge expanded bytes on every streamed read as well as readBuffer. Stage immutable inputs in restricted temporary storage with quotas and expiry for verification and replay.

**Alternatives considered.** Reusing a creator's export job loses scope after departure. Buffering entire ZIPs is unsuitable for 40 GB. Applying entries during verification risks partial recovery.

## Permissions and rollout
**Decision.** Reuse collection update policy (includes CollectionPermission.Admin), exclude personal collections, and use createCollection independently for imports. Default workspace backups and delegation on within platform eligibility. Require admin control of dynamic whole-workspace schedules. Use current source read access for stored new copies and management for in-place originals. Suppress inaccessible names and aggregate details that reveal hidden content.

**Rationale.** A mixed schedule grants maintenance rights without conferring read rights. A previously trusted destination can still be redirected through a credential or endpoint change.

**Alternatives considered.** Creator-only access prevents delegation. Treating bucket access or signatures as user authorization exposes other collections. For missing originals allow team admins with verified team evidence, otherwise deny when scope cannot be proven.
