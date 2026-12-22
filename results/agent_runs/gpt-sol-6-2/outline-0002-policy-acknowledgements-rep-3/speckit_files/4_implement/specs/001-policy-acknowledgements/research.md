# Research — Policy acknowledgements

## Enrollment and sharing

**Decision** — Resolve the union of direct users, selected groups and Everyone on the server. Preview is advisory. Revalidate and reserve the pack, resolve eligibility and apply authorized ordinary grants in the create transaction. Reuse or extract the grant logic behind `documents.add_user` in `server/routes/api/documents/documents.ts`, including attribution, sharing visibility and event context. Reconcile from membership and account events plus a periodic repair pass. Recheck eligibility and access at participation and delivery boundaries. Process later additions in stable user ID order if capacity is contested.

**Rationale** — Existing document policy evaluates collection, group and direct sharing. Overlapping sources and last-source removal need separate source membership and active eligibility. A failed initial send must roll back grants, reservations and enrollment together.

**Alternatives considered** — Static recipient snapshots would miss roster changes. A feature-specific ACL would bypass sharing controls.

## Immutable versions and PDF generation

**Decision** — Capture a request-owned normalized editor snapshot with title, source identity, revision date, digest and private retained assets. Use the issued snapshot in both app and email confirmation panels for the round. Keep the document's live view available through its ordinary read path. Offer managers retained snapshots of that document available to the request, including prior issued versions. Render export PDFs from snapshots using the existing server HTML serialization and an isolated headless Chromium print worker with local, packaged fonts and network disabled. Provision the browser as a deployment dependency in the existing worker image.

**Rationale** — Ordinary edits leave round progress intact. A frozen panel makes the exact version the user sees explicit. `server/models/Revision.ts` scrubs deleted revision content. `server/converters/PdfConverter.ts` imports PDF. Browser rendering preserves formatted and multilingual text using the existing HTML path, with retained local assets and bounded worker resources.

**Alternatives considered** — Live document or revision pointers alone cannot survive deletion. Building a text-only PDF layout would lose rich document structure and require separate layout and font handling.

## Invitation, calendar and delivery

**Decision** — Use high-entropy opaque bearer tokens with indexed digests and encrypted recoverable token material for reminder links. Expire them at request closure or the current due date plus 30 workspace calendar days, whichever comes first. Revoke old generations on rotation, eligibility loss or reissue. Use the configured workspace timezone if available. Persist an optional IANA timezone on the workspace if the checkout lacks one, with UTC fallback. Freeze the effective timezone at issuance. Use durable PostgreSQL delivery rows and Bull workers, with a periodic outbox sweep and reminder catch-up only within the eligible calendar day. On ambiguous SMTP submission, leave the attempt consumed and observable. Retry only failures known to occur before handoff.

**Rationale** — Durable uniqueness handles schedulers and nudges sharing a slot. SMTP cannot verify inbox delivery across worker crashes. Avoiding automatic replay of an ambiguous handoff preserves the duplicate cap. Revocation must take effect on the next request even for an already opened page.

**Alternatives considered** — Stateless signed links require additional state for per-link revocation. Redis-only delivery locks expire and cannot preserve audit or deduplication through restarts.

## Reporting, rollout and integration

**Decision** — Route app and assistant through shared commands and policy checks. Use existing websocket processing for ID-only invalidation and refetch authorized projections. Reuse FileOperation and private storage for queued exports, with a report-specific download authorization check. Compose deployment entitlement, rollout and a default-on workspace toggle at runtime. Self-hosted support lives in core. Use the checkout's deployment and feature flag conventions for staged cloud integration, with a server-side entitlement boundary for Business and Enterprise.

**Rationale** — History authorization must survive source deletion, while live document aggregates follow document read policy. Export status storage may expire independently of evidence. Keeping authorization in shared commands avoids divergent behavior across API and assistant.

**Alternatives considered** — Broadcasting report payloads risks exposing evidence. Using a client feature flag as the authorization gate leaves server entry points exposed.
