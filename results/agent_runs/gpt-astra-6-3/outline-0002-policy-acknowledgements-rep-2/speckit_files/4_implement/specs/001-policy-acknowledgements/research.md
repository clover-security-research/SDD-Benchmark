# Phase 0 decisions

## Ownership and access

**Decision.** Treat current qualifying editors of the root and team admins as owners. Keep the initiating actor separately for attribution and automatic additions. Require current access to inspect every chapter and manageUsers wherever access must be granted. Use explicit GroupUser admin permission for briefing managers.

**Rationale.** The specification names editors as managers and preserves admin recovery. Follow documents.add_user in server/routes/api/documents/documents.ts and group checks in server/policies/group.ts. A former editor or general group member cannot inherit report authority.

**Alternatives considered.** Creator-only control strands requests. Ordinary UserMembership propagates through recreateSourcedMemberships and DocumentMovedProcessor. Separate exact-document grants prevent accidental sharing of later children. Public sharing permission alone cannot authorize a grant.

## Consistency and delivery

**Decision.** Serialize request changes in PostgreSQL, with unique document reservations, immutable response keys and durable delivery records. Use server/services/cron.ts, queue processors and retryable tasks for reconciliation, mail and exports. Resolve local dates from a workspace IANA zone preference, adding an optional field with UTC fallback because Team has no dedicated zone. Freeze zone per round.

**Rationale.** Database constraints cover competing workers. Calendar arithmetic avoids daylight saving drift. Use the existing mail pipeline with send-time checks. Suppress ambiguous delivery retries without provider idempotency to prioritize the daily cap.

**Alternatives considered.** Redis-only deduplication expires. Enqueuing inside a transaction risks premature delivery. Per-recipient synchronous mail would block large sends.

## Identity and intent

**Decision.** Bind opaque invitations to one address, person, round and chapter. Recognize a matching private app session only with explicit trusted-device designation. Otherwise require a fresh emailed code, always on shared devices. Treat unknown devices as shared. Use Redis.ephemeralClient for throttling and short-lived proof.

**Rationale.** Link preview and mailbox possession are distinct. A verified receipt remains accessible in the eligible round.

**Alternatives considered.** Bearer links disclose text when forwarded. Mandatory account login misses signed-out readers.

## Evidence and portability

**Decision.** Capture immutable server snapshots under document locks. Use a dedicated export task modeled on server/queues/tasks/ExportTask.ts and private FileStorage. Add PDFKit through Yarn with licensed embedded fonts and script coverage tests for worker-side PDFs. Use existing @fast-csv/parse for sheets.

**Rationale.** server/queues/processors/RevisionsProcessor.ts runs asynchronously. History alone cannot identify every displayed state. Community document and revision exports reject PDF. A portable renderer works on self-hosted installations. Include canonical text and structured copies for fidelity.

**Alternatives considered.** Live document pointers break after deletion. Browser printing needs an interactive client. Generic export links lack the required current authorization.

## Availability

**Decision.** Use env.isCloudHosted and server-resolved Team.plan with Business/Enterprise rollout cohorts, plus an admin TeamPreference defaulting on. Preserve restricted history reads and retrieval of prepared evidence during suspension. Block new exports while disabled.

**Rationale.** shared/utils/PlanHelper.ts defaults to Community. All self-hosted plans qualify independently. Cloud deployment must supply effective plan and cohort configuration.

**Alternatives considered.** Client-only gating leaves RPC and workers active. Replaying disabled slots violates the delivery rules.
