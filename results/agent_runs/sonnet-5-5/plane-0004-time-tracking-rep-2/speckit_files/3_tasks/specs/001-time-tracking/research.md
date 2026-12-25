# Phase 0 Research: Time Tracking

No `NEEDS CLARIFICATION` remained in the spec; the decisions below resolve the technical open points. (Constitution is an unfilled template; no principle conflicts.)

## R1. Where the feature lives
- **Decision**: New models in `plane/db/models/time_tracking.py`, reusing existing `Project.is_time_tracking_enabled` (already in model and public project serializer) and adding `client_name`, `is_billable_by_default` to Project and `is_billing_manager` to WorkspaceMember.
- **Rationale**: Matches existing layout (`db/models`, `app/views`, `api/views`); no new Django app avoids new migration graph/lockfile entries.
- **Alternatives**: separate Django app (rejected: extra app config, lockfile section, no isolation benefit).

## R2. Instance feature flag
- **Decision**: Instance config variable `IS_TIME_TRACKING_ENABLED` in `plane/utils/instance_config_variables`, default on; checked by a DRF permission/mixin on every time-tracking view and exposed in instance config to the web.
- **Rationale**: Existing mechanism for instance admin toggles; same on Cloud/self-managed (SC-008).
- **Alternatives**: env-only setting (not admin-editable); Django waffle (new dependency).

## R3. One-timesheet-per-week, one-entry-per-cell, immutability
- **Decision**: DB unique constraints: `Timesheet(workspace, user, week_start)`, `TimesheetRow(timesheet, issue)`, and a *timesheet entry* uniqueness `TimeEntry(user, issue, date)` where `source='timesheet'`. Week membership stored as `week_start` on entry (computed in the person's timezone at date-set time). Approval runs in `transaction.atomic()` with `select_for_update()` on the Timesheet; every entry write takes the same lock first and checks status, so a write racing approval blocks and then is refused. A Postgres trigger is not used; the lock-then-check helper `lock_week_for_write()` is the single write path (queryset `update()`/`bulk_*` on TimeEntry are forbidden by a model manager guard + test).
- **Rationale**: Satisfies FR-008/012/020/021 and the concurrency edge case.
- **Alternatives**: optimistic version column only (does not stop a racing write); DB trigger (hard to test/migrate here).
- **"Week changed" detection**: `Timesheet.revision` integer incremented on every entry/row change; approve/bulk-approve carries the revision the approver loaded; mismatch → 409 `week_changed`.

## R4. Timer
- **Decision**: `RunningTimer` unique per (workspace, user) with `started_at` (server time). Start = atomic replace: stop+save previous as entry (capped 1,440 min, flagged for adjustment), create new. Web polls on focus and a 60 s interval (no websocket) so devices converge.
- **Rationale**: Server-side state gives cross-device sharing (FR-002); latest-start-wins per Assumptions.
- **Alternatives**: client localStorage (no cross-device); live server (heavier than needed).

## R5. Duration parsing and rounding
- **Decision**: Server-side parser (`1h 30m`, `1.5` = hours, `90m`, `1:30`); client sends minutes or a string, server is authoritative. Rounding to nearest workspace increment, minimum one increment, applied on save for timer/manual/calendar sources.
- **Alternatives**: client-only parsing (inconsistent between API/CSV).

## R6. Approver routing
- **Decision**: `routing.py` pure function: group entry minutes by project; pick max, tie → project of latest entry; lead = `Project.project_lead`; exclude submitter; fallback `WorkspaceTimeSettings.default_approver`; then all other admins; self-approval only if submitter is the only eligible admin (flagged in activity). Result stored in `Timesheet.approver` (nullable = "any admin") at submission; exposed by `GET …/timesheets/{id}/routing` for the "Goes to" preview.
- **Rationale**: Deterministic, unit-testable.

## R7. Rate privacy
- **Decision**: One `Viewer` object (`visibility.py`) built per request: `workspace_role`, `is_billing_manager`, `project_ids` scope, `can_see_rates`. All serializers use separate "hours-only" and "privileged" serializer classes chosen by `viewer.can_see_rates`; report/exports query builders accept the viewer and refuse value/cost/margin columns otherwise. Derived-rate risks (per-person value, profitability) are privileged-only endpoints returning 403 for others; project leads are NOT privileged (spec Assumptions). Notifications/activity are built from hours-only fields. A contract test walks every time-tracking endpoint as member/guest/lead and greps responses for rate fields.
- **Alternatives**: field-level stripping in a post-hook (easy to miss new fields).

## R8. Rate resolution and snapshot
- **Decision**: `Rate(workspace, user, project|null, bill_rate, cost_rate, currency, effective_from)`; resolution picks the project override if present else default, latest `effective_from ≤ entry.date`. At approval, `bill_rate`, `cost_rate`, `currency` are copied onto each TimeEntry (`rate_*_snapshot`). Reports/exports use snapshot when approved, live resolution otherwise.
- **Rationale**: FR-020, Story 4 #3.

## R9. Reports at scale + cache
- **Decision**: Aggregate in Postgres with composite indexes `(workspace, date)`, `(workspace, project, date)`, `(workspace, user, date)` and a denormalised `project_id`, `workspace_id`, `week_start`, `approval_status` on TimeEntry. Results cached in Redis for ≤ 10 min under a key = hash(report definition, **viewer visibility fingerprint**) where fingerprint = (can_see_rates, sorted project scope ids, or user id for guests). Membership/role change bumps a per-user "scope version" included in the key, so revoked members never hit old cache. If p95 target is missed in load testing, add a rollup table refreshed by beat (documented fallback, not built initially).
- **Alternatives**: materialised views (migration/refresh complexity); no cache (misses SC-002 at 60 concurrent opens).

## R10. Exports
- **Decision**: Celery task `time_export_task` generates CSV (+ Xero-ready column mapping) from live approved entries using snapshots; pre-flight lists entries lacking rates and fails with that list. Payout splits per currency into multiple files. Files stored via the existing exporter storage path (S3 presigned link), `TimeExport` records creator, scope, period, `sent_at`, `sent_by`; `TimeExportEntry` links weeks so reopen can check "in sent export". Restricted to privileged viewers.
- **Alternatives**: synchronous download (large months time out).

## R11. Calendar feed
- **Decision**: Feed URL encrypted with `plane.license.utils.encryption.encrypt_data`; only `host` stored plainly. Fetch with `pinned_fetch_following_redirects(..., max_redirects=5, timeout=20)` + `read_capped_body(5 MB)`. Private-address allowance: pass `allowed_hosts` = workspace network list **per hop** so a listed host cannot redirect to an unlisted private host (to verify during implementation that `_fetch_validated_hop` applies `allowed_hosts` to each hop and add a test; extend helper if not). Error panel returns status + ≤ 2 KB body only when the destination passed validation; `ValueError` from the validator maps to a generic reason. Parse with `icalendar` + `recurring-ical-events`; drop all-day and TRANSP:TRANSPARENT; upsert suggestions by (feed, uid, occurrence start). Beat task every 15 min fans out per-feed jobs for users whose `last_timesheet_opened_at` ≤ 7 days; Sync now rate-limited via Redis key (60 s). 10 consecutive failures → `paused`, notify. Hard Celery time limit 30 s.
- **Alternatives**: OAuth calendar APIs (out of scope: one feed URL for all providers).

## R12. Public API and notifications
- **Decision**: `plane/api/views/time_entry.py` under `/api/v1/workspaces/{slug}/projects/{id}/work-items/{id}/time-entries/` using API-key auth and the same service layer, returning the hours-only serializer unless the token owner is privileged. Notifications through existing notification + email tasks with templates lacking rate fields; in-app via `Notification` model.

## R13. Frontend
- **Decision**: MobX stores in `apps/web/store/time-tracking`, a service class extending `APIService`, routes registered in `apps/web/app/routes/core.ts`, components using Propel/`@plane/blocks`; header timer widget in the workspace header. Optimistic cell edit with debounce, server revision returned for approver view.

## R14. Testing
- **Decision**: Unit (parsing, routing, rate resolution, visibility, rounding, week math), contract (every endpoint × role, lock race using `TransactionTestCase` with threads, privacy sweep, SSRF redirect cases with mocked DNS), web store/unit tests, i18n sync check.
