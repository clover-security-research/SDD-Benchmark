# Directory Sync research

## Protocol and deployment

**Decision** — Use a dedicated Koa router at /scim/v2 with SCIM-specific parsing, discovery, resource projection and error handling. Keep the settings API in Outline RPC. Use the shared cloud origin or configured self-hosted origin. Provider presets supply setup instructions and compatibility normalization at the protocol boundary.

**Rationale** — The existing TypeScript, Koa and validation stack supports a small, explicit SCIM surface. Normalize provider payloads before validation, then keep authorization and mutation logic provider-independent. Discovery advertises the implemented subset. [SCIM core schema](https://www.rfc-editor.org/rfc/rfc7643) · [SCIM protocol](https://www.rfc-editor.org/rfc/rfc7644)

**Alternatives considered** — Generic SCIM server package, per-provider endpoints and workspace URLs. These would introduce another lifecycle abstraction, duplicate handlers or diverge from the shared endpoint requirement.

## Credentials, eligibility and delegation

**Decision** — Use random opaque bearer secrets with indexed SHA-256 digests and transactional rotation. Use a separate APP-authenticated capability for workspace admins and active delegated members. Centralize availability for settings, jobs and SCIM ingress. Select preview and GA by deployment configuration, using the specified dates as release milestones. Use deployment-owned entitlement and preview-flag inputs for cloud and an installation opt-out for self-hosting.

**Rationale** — Opaque secrets support immediate durable revocation and rate limiting per token. Deployment controls support staged rollout and rollback. Existing workspace roles remain the source of general permissions.

**Alternatives considered** — Stateless JWT provisioning credentials, a new workspace role, hard-coded wall-clock rollout and inferring paid eligibility from generic feature flags.

## Provisioning and workspace scope

**Decision** — Reuse User, Group and GroupUser. Keep per-connection bindings and direct two-party workspace links. Normalize and compare emails by exact case-insensitive equality. Use the prior email for cross-workspace matches and validate each link against current allowed domains. Connected workspace wins username lookup, followed by linked workspace UUID order. Ambiguous matches within a workspace are skipped for propagation and never authorized by ID. A linked-only lookup returns an alternate ID. A subsequent update against that ID can update verified profiles and lifecycle in the same direct scope. Roles and groups require a connected-workspace binding.

**Rationale** — Preserves existing accounts and sign-in links to SSO identities while giving callers deterministic lookup and clearly bounded writes. The same normalized email and external identity checks apply to retries and email changes. Persist suspension provenance per source to compose overlapping directory and independent suspensions.

**Alternatives considered** — Domain-wide propagation, transitive links and automatic cross-workspace account creation. Each would confer authority beyond the approvals.

## Session lifecycle and handover

**Decision** — Reuse Outline login completion for a dedicated get-started credential and enforce lifecycle at all access paths. Use a dedicated per-user generation tied to current email and activity. Store digests of reusable random credentials, with a seven-day expiry. Commit revocation and notification intent with the lifecycle change. Use workers for email, socket disconnect delivery and handover, with retry and periodic recovery. Restrict initial transfer eligibility to explicitly supported owner-backed integrations that can be reauthorized by an active owner.

**Rationale** — Existing account and collaboration lifecycles provide shared enforcement points. Keeping a separate credential generation invalidates links after email changes, suspension and later reactivation. Administrator transfer can preserve integration configuration independently of the former owner's keys or grants.

**Alternatives considered** — Existing generic sign-in links whose lifetime or use semantics differ, asynchronous-only suspension, and reassignment of old credentials.

## Groups, telemetry and throughput

**Decision** — Use transactions for group diffs and role precedence, with a revisioned durable role recomputation job on mapping changes. Set a default page size of 100 and hard page ceiling of 1,000. Support a 1 MiB SCIM request with at least 1,000 group member references. Append workspace-scoped redacted diagnostic rows synchronously for one-second visibility, with batched retention cleanup and streamed export. Count unattributable attempts in operational metrics without storing their request data in workspace logs.

**Rationale** — Set-based membership edits and indexed pages avoid per-member requests. Revisions prevent a delayed worker from overwriting newer policy. A shared filter query and cutoff keep output consistent, and bounded capture protects storage and request latency. Design measurements use low-cardinality labels with provider and status.

**Alternatives considered** — Per-member jobs, an eventually consistent logging queue and unbounded exports buffered in API memory.

## Repository integration decisions

**Decision** — Mount through `server/services/web.ts`. Register settings in `app/hooks/useSettingsConfig.ts`. Keep the existing SSO group synchronization and ExternalGroup semantics. Reuse `server/commands/userProvisioner.ts` account matching and `server/utils/authentication.ts` sign-in completion while guarding managed fields against direct and SSO-side writes.

**Rationale** — Existing email sign-in tokens are short lived, IP-bound and consumed on use. The workspace Role guard in `User.checkRoleChange` and existing user suspension events preserve last-active-admin and realtime behavior. Preserve the last active administrator invariant and return 409 on a directory mutation that violates it. Use the same invariant in policy recomputation and expose blocked transitions to operators. Integrate with WebsocketsProcessor, CollaborationAuthorizationProcessor and the OAuth lifecycle, including deferred events with generation checks. Cloud entitlement needs a deployment input because Team.plan in this checkout returns a default.

**Alternatives considered** — Reusing email sign-in tokens, bypassing the last-admin invariant and treating directory operations as SSO group refresh.

**Decision** — Extend Event audit filtering and presentation for a nullable human actor and a recognized Directory Sync source. Keep normal activity filters. Extend Metrics for latency distributions. Use existing cron infrastructure for retention and handover reminders. Share log redaction primitives and handle semantic secret paths and malformed payloads separately.

**Rationale** — Current event filtering and presentation assume a human actor. Directory writes require authentic provenance. SCIM diagnostics need provider-specific fields that generic application logging may strip.

**Alternatives considered** — A synthetic privileged user, storing raw request data and deriving percentiles from counters.
