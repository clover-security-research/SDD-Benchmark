# Research: Policy Acknowledgements

All items were decided without user input. The Technical Context has no NEEDS CLARIFICATION.

## R1. Where the feature lives
- **Decision**: Core `server/`, `app/`, `shared/` (not a plugin).
- **Rationale**: It extends documents, groups, events, websockets, MCP and team preferences. Plugins in this repo are integrations behind provider hooks.
- **Alternatives**: A plugin. Rejected for lack of extension points.

## R2. Email-link confirmation
- **Decision**: Link carries `requestId`, `userId`, `round` and an HMAC-SHA256 signature (keyed on `env.SECRET_KEY` plus a purpose string, compared with `safeEqual`). `GET /acknowledge/:token` renders a page and records nothing. The page's confirm button calls `POST /api/acknowledgements.confirmByLink` with the token. The endpoint checks that the request is open and the round is current. Invalid, tampered or unknown tokens return one generic response.
- **Rationale**: Satisfies FR-011 and SC-008 (scanners only issue GET). It reuses the HMAC pattern from `ShareSubscription` and `NotificationSettingsHelper`. The page shows the intended recipient with "This isn't me" (US2.7).
- **Alternatives**: Record on GET (rejected: scanners). One-time random tokens in the database (rejected: needs more storage; the signature binds the round so supersession is free).

## R3. Idempotent, immutable responses
- **Decision**: Unique index on `(requestId, documentId, userId, round)`. Confirm uses `findOrCreate`-style insert with conflict handling and returns the existing row. A migration-created Postgres trigger raises on UPDATE and DELETE of `acknowledgement_responses`. The foreign keys to request, document and user use no cascade delete (`ON DELETE RESTRICT`), and users and documents are soft-deleted (paranoid), so rows survive. Team permanent deletion remains the only path that removes them, which is documented as legal-review scope.
- **Rationale**: FR-012, FR-020, SC-003.
- **Alternatives**: Application-only hooks (bypassable). Append-only audit via events only (not queryable for the report).

## R4. Withdraw versus retention
- **Decision**: Withdraw sets `state = withdrawn`, `withdrawnAt/By`, revokes request-only access and writes an `acknowledgements.withdraw` event. Responses stay. Normal queries filter withdrawn requests out. Admins read them via the audit log.
- **Rationale**: Spec assumption (immutability wins).

## R5. Access grants that can be undone
- **Decision**: Grant view access with `UserMembership`/`GroupMembership` rows for the document (the existing sharing model), and record each grant in `acknowledgement_access_grants`-style columns on the audience member (`grantedMembershipId`). On withdraw, remove only memberships we created and that still exist. Everyone requests use per-user grants, not a workspace-wide permission.
- **Rationale**: FR-005 and US7.2 require that pre-existing access is kept. Grants appear in sharing like any other share.
- **Alternatives**: A synthetic permission checked at read time (rejected: invisible in sharing, touches every policy).

## R6. Audience resolution and sync
- **Decision**: Audience *sources* (user, group, everyone) are stored as JSON on the request, and the resolved people as `acknowledgement_audience_members` rows with a `source` and `addedAt`. A processor reacts to `groups.add_user`, `groups.remove_user`, `users.signin`-independent `users.create`, `users.suspend`, `users.delete`, `users.activate` and document archive/delete/unpublish/move events. A cap of 10,000 is enforced in the creator and the syncer.
- **Rationale**: Existing processors (`UserCreatedProcessor`, `UserSuspendedProcessor`, `DocumentArchivedProcessor`) show the pattern.

## R7. Reminders
- **Decision**: Hourly `CronTask` (partitioned). For each open request, compute the due slots in UTC (due −3 days, due day, then every 7 days) using a pure function in `shared/utils`. For each outstanding, active member it inserts a row into `acknowledgement_reminders` with a unique `(requestId, userId, round, slotKey)` and also a unique per-day `(requestId, userId, day)` index. Only a successful insert schedules the email, so concurrent or repeated runs send once. Nudge inserts into the same ledger with a `nudge` slot and the same per-day constraint. A late run sends only the most recent missed slot.
- **Rationale**: FR-029, FR-031, SC-005. Auto-close runs in the same task at due + 30 days.
- **Alternatives**: Delayed queue jobs per slot (rejected: hard to reschedule on due-date change).

## R8. Authorization model
- **Decision**: New policy `acknowledgementRequest` with `read` (owner/admin full, member limited), `create` (can `update` the document, published, not archived/template, feature enabled), `manage`, `recordInPerson` (`GroupPermission.Admin` of a group in the audience). Two presenters: `presentAcknowledgementRequest` (counts and own status only) and `presentAcknowledgementReport` (owner/admin only).
- **Rationale**: FR-001, FR-013, FR-024. Spec "Manager" maps to `GroupPermission.Admin`.

## R9. Realtime privacy
- **Decision**: `WebsocketsProcessor` emits aggregate progress to the document channel (`acknowledgements.progress` with counts only) and personal status to `user-{id}`. Full rows go only to a per-request owner channel limited to users who pass the `manage` policy at join time.
- **Rationale**: FR-024, FR-025, SC-004, SC-006.

## R10. Evidence export
- **Decision**: A `FileOperation`-style export task builds a ZIP with `archiver` (already used by exports): `evidence.csv` (title/updated header, one row per audience member per round, with formula-injection escaping by prefixing `'` for cells beginning `= + - @ \t \r`) and the policy PDF. The PDF uses the existing document HTML export path rendered to PDF if available, with a fallback to a print-styled HTML file noted in tasks. It emails a signed download link via the `ExportSuccessEmail` pattern.
- **Spreadsheet format**: CSV (opens in spreadsheet tools, no new dependency). **Alternatives**: XLSX (new dependency).
- **Open risk**: no server-side PDF renderer exists in the repo. Tasks must confirm one (e.g. headless rendering already used for exports) before committing to PDF. If none exists, the fallback is a self-contained HTML print version, recorded as a deviation.

## R11. Gating
- **Decision**: `TeamPreference.PolicyAcknowledgements` (default true), a server env flag `ACKNOWLEDGEMENTS_ENABLED` (default true, staged rollout), and a `PlanFeature.PolicyAcknowledgements` entitlement for Business and Enterprise, always granted on self-hosted. The check lives in one helper used by routes, tasks, emails and MCP.
- **Rationale**: FR-032, following `teamHasEntitlement`.

## R12. CSV in-person upload
- **Decision**: Multipart upload or a JSON `rows` array parsed server-side. Reject over 2,000 rows while reading, using bounded streaming. Per-row results are returned (`recorded`, `skipped` with a reason).
- **Rationale**: FR-015–FR-017 and the bounded-read security rule.

## R13. Frontend placement
- **Decision**: Banner above the document body, a "To confirm" section in the sidebar and home list, a Report tab beside History in the document sidebar, and a mobile-first public route `/acknowledge/:token`. Stores use `CoalescedFetch`.
