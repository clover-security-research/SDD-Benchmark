# Research — Time Tracking

## Repository fit and data ownership

**Decision.** Extend Plane's Django monolith and React web app. Put durable time data in PostgreSQL, shared rules in a Django domain module, async work in Celery, and report snapshots in the existing Redis-compatible cache. Keep the project tracking switch on Project. Add time tables with the normal Django migration and generated migration lockfile.

**Rationale.** Project already owns `is_time_tracking_enabled` and `project_lead`. The exporter enum mentions worklogs, but repository inspection found no corresponding worklog model or API to migrate. User already has `user_timezone`. The app and API-key interfaces are separate DRF entry points over the same database.

**Alternatives considered.** A separate service would split authorization and locking. Extending the exporter enum alone would leave the time ledger and approval states undefined.

## Entry writes, timers, and weekly cells

**Decision.** Share an eligibility resolver and transactional write service across both API surfaces, CSV, calendar conversion and timers. Use local dates and canonical Monday keys. Treat grid totals as exact minutes. Round newly logged manual, timer, API and calendar durations on save, with explicit input bounds and a minimum positive result. Stamp timers with the start date in the owner's timezone and snapshot the project default at start. Use a per-person transaction lock and active timer ID, plus idempotent action results. Confirming a stop saves the entry and clears the timer together. If saving is blocked, keep the timer with a frozen stop timestamp when the owner has already requested stop.

**Rationale.** Direct writes could race with grid replacement, approval or item deletion. An exact total preserves FR-007 when the rounding preference changes between entries. A durable active timer plus idempotency works across browser and workspace boundaries. Browser focus, action responses, cross-tab updates and periodic server refresh converge on the same timer.

**Alternatives considered.** Client-only timers, rounding grid totals after subtraction, and one derived row per entry all fail a persistence or reconciliation requirement. Continuous live messaging adds infrastructure beyond the cross-browser synchronization requirement.

## Review, deletion and exports

**Decision.** Use a monotonic content version and row locks. Lock participating timesheets in stable order before locking exports. Coordinate entry writes and issue deletion on the issue rows, acquiring issue locks before week locks when both are needed. Use stored approver assignment and live eligibility at review time, including self-review exclusion. Write audit events transactionally and schedule notifications on commit. Generate private immutable export artifacts with durable entry membership and recheck on send.

**Rationale.** Approval and a correction need a single observable ordering. Reopen and mark-sent share the same week locks, and export publication must join that protocol. Existing `IssueActivity`, `Notification`, export tasks and formatters provide integration points. A snapshot cannot rely on the legacy exporter download token for finance authorization.

**Alternatives considered.** Timestamp comparison has ambiguity under rapid writes. Storing approval on every entry creates duplicated lock state. Recomputing an export at download would make reconciliation with the sent file unreliable.

## Rates and report performance

**Decision.** Use effective-dated decimal rates in one currency per rate row, with project bill override before default bill and a separately resolved cost rate. Calculate amounts by entry date, with decimal arithmetic and currency-aware formatting. Preserve separate monetary buckets. Include report scope, finance capability, normalized definition and snapshot window in cache identity after fresh permission resolution. Reuse in-flight computations by key, and use indexed SQL aggregates and effective-rate lookups. Benchmark cold and warm workloads on PostgreSQL before adding persisted rollups.

**Rationale.** Reports can reuse results for equivalent viewers while permission changes take effect on the next request. Filtering after aggregation can disclose inaccessible totals. Existing analytics scope tests provide a model for asserting direct-link and cache isolation.

**Alternatives considered.** Per-viewer caching defeats reuse across equivalent viewers. Per-workspace caching leaks project totals. Per-row ORM rate queries scale poorly. A materialized reporting system adds invalidation and operational cost before performance measurements.

## Calendar integration and rollout

**Decision.** Use existing Celery Beat and background tasks for a 15-minute eligibility sweep. Plan a maintained ICS parser and recurrence expansion dependency through the existing uv workflow, with versions selected during implementation against the pinned stack. Store authenticated encrypted feed URLs using a deployment secret, expose host only, and apply the deployment and workspace destination policy on each network request. Keep a separate durable occurrence-conversion record. Start with a server-side availability check backed by instance configuration and Cloud entitlement, then layer workspace calendar and project tracking settings.

**Rationale.** A scheduler plus per-feed concurrency control supports both periodic and explicit refresh. A dedicated conversion record survives disconnect and worklog removal. The same effective availability check can gate UI, DRF endpoints and workers across deployments.

**Alternatives considered.** Browser fetches expose feed URLs and do not support reliable scheduling. Treating a URL as an unrestricted integration destination does not meet the hosting requirement. Implementing recurrence parsing from scratch increases calendar compatibility risk.

## Business rules selected for implementation

**Decision.** A private project lead must still be active in that project to act on a project-routed review. The fallback is the active workspace default approver, then active workspace admins. If no independent reviewer exists, preserve the week as draft and surface a configuration error. Reopening preserves the previous routing and uses a new content version. A mixed-project reviewer sees hours summaries across the week and entry detail only within allowed projects.

**Rationale.** Stored routing avoids silent reassignment after corrections, and preserving a draft with no reachable approver makes the recovery path explicit.

**Alternatives considered.** Choosing the second-ranked project or allowing self-approval diverges from the documented fallback and review policy.

**Decision.** Use an optional project client-name field as the client grouping key within the workspace, and an explicit finance-managed contractor flag per person. Group label reports by every matching label and compute overall totals at entry grain. Report value and cost in their own currencies, with margin only where amounts share a currency. Use a fixture-backed Xero invoice-import mapping and group billing artifacts by currency. A scoped export with missing rates stays blocked with a finance-only issue list. Regeneration creates a new export revision.

**Rationale.** This supports the requested workflows without introducing a client master, foreign exchange or invoicing service. Overall totals remain reconcilable when an item has several labels.

**Alternatives considered.** Inferring contractor status from guest access or blending currencies would produce incorrect payouts or margins. A generic CSV with a Xero filename would not verify compatibility.

## Existing estimates and other integration decisions

**Decision.** Add optional minutes mappings to existing estimate points or categories. Display the native estimate everywhere and derive remaining minutes when a mapping exists, clamped at zero with an over-estimate indicator. Existing points and historical data keep their current meaning. Count utilization as billable minutes divided by logged minutes, with an empty ratio for zero hours.

**Rationale.** Existing estimate values are point or category strings and supply no conversion to time. The specification has no capacity denominator.

**Alternatives considered.** Treating points as hours produces misleading remaining time. A separate capacity-planning model is outside this feature.

**Decision.** Reuse the guest work-item visibility predicate in `plane/app/permissions/base.py` and start from the soft-delete filtered `Issue.objects` queryset so archived items remain eligible. Cover delete operations in the web, integration and intake endpoints, plus project cascades. Extend workspace notifications to include and navigate timesheet entities. Reuse the pinned transport in `plane/utils/url_security.py` with a separate calendar destination policy and the authenticated encryption pattern in `plane/license/utils/encryption.py`.

**Rationale.** The default active-issue manager filters archived items. The inbox currently lists issue entities. The transport's trusted-host option permits approved internal hosts and needs the calendar policy to impose an exclusive destination restriction where configured.

**Alternatives considered.** Reusing only the ordinary issue list, issue-only inbox or trusted-host option would miss explicit requirements.

**Decision.** For Xero, finance supplies the exact contact name and a unique invoice reference per currency. Preserve the official template headers. Map logged date, person, work item and work description to the line description, hours to quantity, and rate to unit amount. Include a standard detail CSV for reconciling Plane's line amounts. [Xero customer invoice import](https://central.xero.com/0/article/Import-customer-invoices-GL)

**Rationale.** Xero's draft-invoice importer uses a fixed template and groups line items by invoice reference.

**Alternatives considered.** Adding custom amount columns to the Xero template risks breaking import. An API integration would exceed the CSV scope.
