# Phase 0 decisions

## Availability and ownership

- Decision — Extend PlanFeature in shared/types/plans.ts and TeamPreference in shared/types/team.ts. Self-hosted bypasses the cloud cohort and tier test. Cloud requires enabled cohort and Business or Enterprise. Missing preference means enabled. Use an optional workspace IANA zone with UTC fallback and pin it per round.
- Rationale — A single server capability can drive clients and workers. No workspace zone was apparent on Team. Treat the creator and current root document owners as request owners while active and still able to edit every chapter. Admins have workspace evidence access even after deletion. Require ordinary sharing authority for all new grants.
- Alternatives considered — Giving every editor reports would disclose identities beyond the owner role. Browser-local scheduling disagrees across clients.

## Access and audience

- Decision — Mirror documents.add_user in server/routes/api/documents/documents.ts with manageUsers and recipient read checks. Add explicit provenance on UserMembership and exclude temporary rows from inheritance and descendant expansion in authorization, queries and hooks. Show these read grants under the sender in Sharing. Suppress ordinary share mail.
- Rationale — sourceId already tracks inheritance. Manual adoption or upgrade detaches provenance. Explicit revocation leaves a block until an authorized human repairs access. Reconcile from membership events with periodic repair and live checks at use.
- Alternatives considered — Group-wide grants and recursive root shares leak omitted or newly created documents. A send-time user list misses later joins.

## Text and identity

- Decision — Display a server-produced read-only snapshot for assent, using persisted ProseMirror content with DocumentHelper fallbacks for older documents. Bind its opaque version ID to title, content and revision metadata under the document lock. Require another review when changed. Keep immutable copies independently of revision cleanup.
- Rationale — Collaborative edits and revision batching can change the displayed text between requests. A normal login token grants too much access. Use a dedicated mailbox challenge with atomic Redis GETDEL and a short document-scoped session.
- Alternatives considered — A link alone is forwardable. A revision pointer alone cannot survive deletion.

## Delivery and export

- Decision — Use CronTask and BaseTask in server/queues/tasks/base, durable SQL delivery reservations and BaseEmail.beforeSend. Follow NotificationsProcessor for optional channels. Model a dedicated evidence job on ExportTask and private FileStorage. Use a worker-only PDFKit dependency with embedded licensed Unicode fonts and pagination for reference text, installed with Yarn during implementation.
- Rationale — Queue retries can outlive permissions. Generic fileOperations redirects do not enforce request policy. DocumentConverter handles PDF input. A self-contained renderer supports self-hosting without an external conversion service.
- Alternatives considered — Browser printing cannot run unattended. Generic exports risk broader listings. Prefer at-most-once handoff when provider acceptance is uncertain, flag uncertain deliveries for review instead of blind retries.

All planning decisions are resolved. Validate font coverage, grant isolation and delivery races before rollout.
