# Phase 0 research

## Availability and user interface

- Decision — Reuse Project.is_time_tracking_enabled (off), project_lead and active memberships. Add an instance configuration switch and Cloud plan allowlist in plane.license. Resolve the current plan server-side through a deployment adapter, defaulting unknown Cloud plans to unavailable. Self-managed 1.14 defaults available. Expose effective capabilities to both clients.
- Rationale — apps/api/plane/db/models/project.py already stores the flag. Guard generic app and v1 project serializers as well as settings writes. No literal Worklog placeholder surfaced in apps/web item code. Mount Time once in shared detail content and use the existing time estimate system's hours from packages/constants/src/estimates.ts.
- Alternatives considered — Duplicate flags can drift. Hiding navigation alone leaves API writes open. Never infer duration from points.

## Consistency and authorization

- Decision — Share one Django command layer between plane.app and plane.api. Lock a stable user row for timer changes and weekly parent rows for entry writes. Require opaque review versions. Use PostgreSQL transaction tests with independent connections.
- Rationale — Empty weeks and absent timers cannot themselves be locked before creation. Submitted weeks remain mutable. Plane soft deletes and bulk operations require explicit guards alongside foreign keys.
- Alternatives considered — Device-local timers, cache mutexes and timestamps alone cannot guarantee exactly one interval or detect every correction.

## Calendar ingestion

- Decision — Add pinned icalendar and recurring-ical-events dependencies via uv with lockfile and compatibility fixtures. Expand a bounded local window in an isolated Celery job with CPU, occurrence and memory limits. Use the Fernet pattern in plane/license/utils/encryption.py with fail-closed encryption. Adapt plane/utils/url_security.py pinned hops and capped reads for a calendar-specific policy.
- Rationale — No ICS parser is declared. Recurrence exceptions, cancellations and timezone rules make manual parsing unreliable. Validate every DNS result and pin the approved connection while retaining TLS hostname verification. Never widen shared URL policy.
- Alternatives considered — Provider OAuth excludes published feeds. Direct unrestricted requests and raw error bodies expose private data.

## Reports and settlement

- Decision — Aggregate filtered entries in PostgreSQL, cache authorized projections in Redis and prepare immutable private files through Celery. Treat contractor status as effective-dated. Assume Xero sales invoice line import with finance-configured account, tax and invoice metadata, validated against a receiving-team fixture before release.
- Rationale — ExporterHistory alone cannot prove which weeks or rates were used. No receiving template was supplied. Keep the mapping configurable and reject incomplete profiles or inconsistent line rounding.
- Alternatives considered — Static shared results leak after revocation. Rebuilding sent files from live rates changes history. Separate reporting infrastructure adds replication lag and operational cost without measured need.
