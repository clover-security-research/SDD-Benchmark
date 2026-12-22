# Research — Directory Sync

## Protocol and provider compatibility

**Decision** — Mount a Koa router at /scim/v2 with its own authentication, body limits, SCIM error handling and presenters. Keep provider normalization at the boundary and validate a single canonical representation before invoking commands. Use RFC 7643 schema metadata and RFC 7644 list, PATCH and error semantics. Advertise only implemented capabilities. Build scoped equality parsing and atomic PATCH with fixture coverage for each provider.
**Rationale** — Outline RPC errors and pagination differ from SCIM. A bounded parser can support the specified filter grammar without exposing raw SQL or claiming general filter support.
**Alternatives considered** — Extending standard RPC responses or adopting a separate SCIM service would complicate compatibility or duplicate Outline authorization and lifecycle transactions. [Core schema](https://www.rfc-editor.org/rfc/rfc7643.html) · [Protocol](https://www.rfc-editor.org/rfc/rfc7644.html)

## Workspace identity and concurrency

**Decision** — Persist explicit reciprocal workspace-pair approvals scoped to a verified domain and durable account links resolved by exact normalized email. Resolve matches against the old email before changing it. Recheck approvals, verification and matching under transaction locks. Keep aliases derived from the authorized identity link and account IDs. Serialize writes, disablement and last-admin checks with workspace locks acquired in stable order, then lock affected records for updates.
**Rationale** — Stable IDs survive email changes. A workspace pair permits direct revocation and keeps approval non-transitive. Bind existing target accounts only when the match is unique, and never create a foreign account as a side effect.
**Alternatives considered** — Shared-domain inference, transitive trust and cross-workspace matching by externalId would conflate scope or provider namespaces.

## Credentials and access

**Decision** — Use a public connection selector and random secret with a constant-time verifier comparison, two token slots, and a Redis limiter keyed by connection. Reuse app session issuance only after a dedicated, transactionally consumed email grant. Make suspension authoritative at credential validation and evict authenticated socket sessions after commit using shared infrastructure.
**Rationale** — Immediate disablement and a bounded rotation window require persistent state. Single-use grants, workspace checks and credential deletion prevent replay and preserve SSO account linking.
**Alternatives considered** — Outline API keys carry different privileges. A reusable JWT welcome URL cannot enforce single use on its own. Deleting accounts would remove continuity and risk content loss.

## Read performance and deferred work

**Decision** — Index normalized identities and stable paging keys. Cache bounded canonical list results using a committed database revision vector for the source and applicable linked scope. Advance revisions in the same transaction as visible changes, including local changes and scope removal. Check revisions before cache population and use TTL and size bounds. Use Redis only as an accelerator. Persist deduplicated deferred work intents in the write transaction, wake the worker after commit and retry from persisted intent.
**Rationale** — TTL-only caches permit stale reads after acknowledged writes. After-commit wakeups keep scheduling failures from changing an already committed response. Version photo work, mapping work and message grants so stale worker attempts cannot restore superseded state.
**Alternatives considered** — Caching full directory snapshots, synchronous mail delivery and one job per membership would amplify load or couple the response to external services.

## Diagnostics and rollout

**Decision** — Redact every recorded field before asynchronous handoff using an allowlist for header values, recursive sensitive-key filtering and known-secret removal across paths, query and bodies. Keep searchable email and external ID fields within workspace authorization. Use bounded diagnostics and an indexed expiration cutoff on both queries and periodic purge. Gate cloud via entitlement and staged rollout configuration, and self-host via a default-on operator switch. Validate provider setup with actual test directories where available.
**Rationale** — Diagnostics need repeatable filtering and fast visibility while keeping secrets out of queues, logs and error reports. Deployment configuration can move release dates without code changes.
**Alternatives considered** — Raw request snapshots and calendar-driven feature activation would expose credentials or enable workspaces outside the intended rollout.

Repository integration anchors include `server/commands/userProvisioner.ts` for exact verified SSO matching and managed-field guards, `server/utils/authentication.ts` for the workspace session and home redirect, `User.checkRoleChange` for the workspace role lock, and `WebsocketsProcessor` and `CollaborationAuthorizationProcessor` for suspension propagation. Delete API keys, OAuth authorizations and pending OAuth codes under the suspension transaction. Serialize issuance and refresh with suspension and fence any delayed cleanup by lifecycle generation. Reuse ordinary suspension events for socket invalidation. Use `Event.createFromContext` for transactional audits and `CleanupOldEventsTask` as the batched-retention model. Register settings in `app/hooks/useSettingsConfig.ts` and extend plan entitlement checks through `shared/utils/PlanHelper.ts`. Keep raw SCIM input and one-time RPC token output outside generic request tracing.
