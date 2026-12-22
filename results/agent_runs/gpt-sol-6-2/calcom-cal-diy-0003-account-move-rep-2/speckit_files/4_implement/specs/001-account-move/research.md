# Account Move research

## Runtime and storage

**Decision** — Use the existing database-backed InternalTasker and authenticated task cron. Queue opaque operation IDs. Store archive objects on a private durable volume shared by web and worker replicas, with PostgreSQL holding ownership, state, expiry and opaque object references. Use atomic publish and an expiry sweep with orphan reconciliation. Use the existing server runtime and a vetted streaming ZIP codec, with fflate a candidate already in the lockfile. Obtain the repository's dependency and schema approvals in the implementation phase.

**Rationale** — `packages/features/tasker/internal-tasker.ts` and `apps/web/app/api/tasks/cron/route.ts` provide a self-hosted execution path. File streaming isolates large transfers from tRPC and database rows. Publish only after the export generation is still current. Measure queue delay and configure the beta worker cadence to leave time for generation within the sub-minute readiness target.

**Alternatives considered** — Synchronous handlers tie long jobs to requests. Database archive blobs burden the primary database. A new external queue or object store adds a deployment dependency.

## Intake and trust

**Decision** — Use bounded streaming upload and a common versioned validator. Apply the policy in `packages/lib/ssrfProtection.ts` through a server transport that validates each hop and enforces the approved destination at connection time. Cap requests, responses and expanded archives. Require explicit admin-configured private origins. Bind email attestations to the stable source instance and user, normalized email, issuance/validity window and a digest of the portable payload. Configure trusted signer keys independently on the destination. Encrypt supported connection envelopes to a recipient key obtained through destination trust configuration. Use existing destination encryption and authorized app adapters on restore.

**Rationale** — An editable ZIP, a valid download link and an email-shaped profile field provide no independent verification. Existing password hashing, open-sign-up policy and verification in the self-hosted signup route remain authoritative. Editable bundles without valid attestations use standard confirmation. Provider or legacy credential formats without a safe portable path produce reconnection warnings.

**Alternatives considered** — Trusting certificate transport alone cannot authenticate the email claim inside an edited file. Sharing a deployment-wide encryption secret expands the trust boundary. Public URL schema validation alone cannot enforce policy for redirects and the actual connection.

## Identity and reapplication

**Decision** — Scope stable mappings to destination user, source instance, source user, entity kind and source ID. Use existing account-owned event-type slug matches when there is no mapping. Serialize writes per target with a fenced lease, enforce uniqueness in PostgreSQL, and commit mappings and checkpoints with writes. Record source snapshot precedence so an older retry cannot roll back a newer applied record. Cal.com adapters generate a normalized snapshot at retrieval time using remote IDs.

**Rationale** — `packages/prisma/schema.prisma` gives bookings a globally unique public UID and local numeric primary key. Reconciliation preserves attendee links and prevents duplicated children or records after interruption. Source-scoped mappings prevent collisions between unrelated snapshots.

**Alternatives considered** — Generating fresh booking UIDs breaks existing links. Retrying through booking mutation services risks attendee and integration side effects. Whole-account rollback conflicts with independently committed steps.

## Cal.com and rollout

**Decision** — Implement a bounded, paginated read adapter that produces the same validated snapshot. Normalize supported fields using documented v2 endpoints, preserve the approved service origin for every key-bearing request and surface missing capabilities as warnings. Keep Cal.com keys request-scoped through retrieval. Use `packages/features/flags/config.ts` and the existing feature repository, with an explicit default change in the v6.5 release.

**Rationale** — Common preview and persistence preserve identical merge behavior for all entry points. The external adapter has no app connection portability contract.

**Alternatives considered** — A bespoke import pipeline duplicates reconciliation and reporting. Persisting keys for background retries extends secret retention.
