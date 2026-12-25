# Research: Time Tracking

No `NEEDS CLARIFICATION` remained in Technical Context. The decisions below were made autonomously (no one was available to answer) and are recorded for review.

## 1. Visibility scoping (rates, reports, projects)
- **Decision**: One `ViewerScope` object (member project ids + `privileged` = workspace admin or billing manager) built per request in `utils/time_tracking/scope.py`. Every queryset, aggregation, export and serializer selection takes it. Unprivileged serializers are separate classes that *omit* rate fields (not null them).
- **Rationale**: FR-033/036 and SC-004/006 fail on any single missed surface; centralizing makes them testable by one contract test that sweeps all endpoints.
- **Alternatives**: per-view checks (rejected: easy to miss); DB row-level security (rejected: not used elsewhere in Plane).

## 2. Report caching
- **Decision**: Cache aggregated results in Redis/Django cache for 10 min under key `ttrep:{workspace}:{report_hash}:{scope_hash}` where `scope_hash` = hash of (sorted member project ids, privileged flag). Store `computed_at`. Exports bypass cache.
- **Rationale**: Satisfies FR-038: same scope → identical figures; never cross scopes. Existing `utils/cache.py` keys per user only, which would lose sharing; a custom key is needed.
- **Alternatives**: per-user keys (rejected: 60 leads would each recompute); materialized rollup table (deferred; add `(workspace, project, date)` composite indexes first and revisit only if p95 misses 1.5 s at 2 M rows).

## 3. Approval concurrency and "approve what was reviewed"
- **Decision**: Approve/reject/reopen run in `transaction.atomic()` with `select_for_update()` on the `Timesheet` row; every entry write (create/update/delete/move, timer stop, calendar convert, API, import) takes the same lock on the target week(s) (lock ordering: by timesheet id) and re-checks status. The client sends `content_version` (a hash over entry ids, durations, dates, billable, updated_at, row ids) from when the card was loaded; approve recomputes under the lock and returns `409 week_changed` on mismatch.
- **Rationale**: Closes the check-then-write race (FR-026/027, SC-007).
- **Alternatives**: optimistic version integer on timesheet (equivalent; hash chosen so edits that net to no change don't block); DB triggers (rejected).

## 4. Approver routing
- **Decision**: Pure function in `routing.py`: lead of project with most minutes (tie → project of most recent entry), skipping the submitter and inactive users; else workspace default approver (if active member, not submitter); else all other workspace admins; submitter-as-admin only as last resort. Stored on submit; recomputed on resubmit and when an approver is deactivated.

## 5. Calendar fetching (SSRF)
- **Decision**: Reuse `plane/utils/url_security.pinned_fetch_following_redirects` (DNS pinning, per-hop validation, `allowed_hosts`/`allowed_ips`), with 20 s timeout, 5 redirects, `read_capped_body` 5 MB. The workspace "network servers" list (hostnames/CIDRs) feeds `allowed_hosts`/`allowed_ips`. Failure excerpts (2 KB) stored only when the first hop passed the rules; else a generic reason code. Redirect hops that leave an allowed internal host must pass the public rule on their own (verify helper semantics during implementation; extend helper if it applies the allow-list to all hops).
- **Parsing**: `icalendar` + `recurring-ical-events` (new deps via `uv add`) for RRULE expansion; skip all-day (date-only DTSTART) and `TRANSP:TRANSPARENT`; dedupe key `(feed, UID, recurrence start)`.
- **Secret storage**: feed URL encrypted at rest with Fernet derived from `SECRET_KEY` (pattern used for encrypted instance configuration; confirm helper in `license/utils` during implementation, else add a small `utils/encryption.py`); API returns host only.
- **Alternatives**: user-supplied OAuth calendars (out of scope: two-way sync/OAuth).

## 6. Scheduling
- **Decision**: One beat entry (`*/15`) dispatches per-feed sync tasks for feeds whose owner opened the timesheet within 7 days (`last_opened_at` on the feed owner's workspace membership/timesheet), not paused, and workspace calendar setting on. "Sync now" throttled 1/min via cache key. Pause after 10 consecutive failures + notification.

## 7. Exports
- **Decision**: Celery task generates CSV (Xero-ready variant is a column mapping), uploads to the existing asset storage, records `TimeExport` (kind, period, scope, ran_by, file, sent_at), and serves a presigned URL (short TTL) only to the requester. Figures are frozen in the file; `sent_at` set blocks week reopen. CSV cells pass through existing `utils/csv_utils.sanitize_csv_value`. Entries with no effective rate are listed with a "needs rate" status.

## 8. Feature flag
- **Decision**: Add `ENABLE_TIME_TRACKING` to instance configuration variables (existing instance-config mechanism, default on for self-managed per FR-046); checked by a DRF permission mixin and exposed in the instance config API for the web to gate UI. Existing project switch stays the per-project gate (`time_tracking_disabled` error code).

## 9. Timer
- **Decision**: `RunningTimer` unique per (user, workspace); start on another item stops/saves the old one atomically. Stored `started_at` (UTC) and `started_local_date` (user timezone at start) so the entry lands on the start day. Elapsed is capped at 1,440 min on stop. Client polls/refreshes on focus; `If-Match`-style `timer_version` gives the conflict notice.

## 10. Duration parsing & rounding
- Implemented server-side (`duration.py`) and mirrored in a small TS helper for instant UI feedback; server is authoritative. Rounding up to next increment, min one increment, max 1,440.

## 11. Frontend placement
- New route group under `/:workspaceSlug/time/*`, MobX stores in `apps/web/store/time-tracking/`, shared types in `packages/types`, new i18n namespace `time-tracking` for every locale (translate skill). Replace the empty "Worklog" state in the work-item peek with the **Time** tab.

## 12. Metrics (FR-045)
- Emit structured log events / existing analytics hooks (`logger` + PostHog-style event helper if present) for adoption, approval latency, sync failures, report latency/reuse. Concrete metric names listed in the PRD are not in the repo; tasks should log named events and leave dashboards out of scope.
