# Phase 0 research

These decisions resolve the design choices in [the specification](spec.md). Paths below are relative to the repository root.

## Access and estimates

**Decision.** Use one policy and reference resolver for both API mounts in apps/api/plane/urls.py. Query nondeleted issues including archives and apply current project and item visibility before returning any metadata. Resolve identifiers in the selected workspace only. Use the configured Time / Hours template in packages/constants/src/estimates.ts and convert its numeric value to minutes only when that system is identifiable.

**Rationale.** Issue.issue_objects excludes archives. EstimatePoint.value is text and numeric point scales overlap hour scales. Preserve explicit template identity when missing for new selections and leave ambiguous legacy estimates unavailable until confirmed.

**Alternatives considered.** Default issue search loses eligible items. Inferring hours from a numeric value changes point semantics.

## Concurrency and time

**Decision.** Use PostgreSQL transactions, a user-scoped timer version and a weekly content revision. Split elapsed UTC intervals at owner-local midnight using zoneinfo and a timezone captured at start. Apply rounding per positive segment and partition a long DST day into bounded entries. For an edited stop duration allocate elapsed minutes proportionally across days by largest remainder before rounding, showing the resulting split for confirmation.

**Rationale.** A week exists even without entries. Locking it serializes approval with additions. A stable user row also serializes first starts across workspaces.

**Alternatives considered.** Browser timers drift across devices. Locking existing entries alone misses concurrent inserts.

## Calendar transport

**Decision.** Add pinned icalendar and recurring-ical-events through uv after compatibility tests against the six provider fixtures. Expand only the two local weeks with bounded worker resources. Use Celery beat and a dedicated egress policy for reads. Reuse the Fernet pattern in apps/api/plane/license/utils/encryption.py with a deployment-managed key and fail on empty encryption results.

**Rationale.** Published feeds need timezone definitions, recurrence exceptions and cancellations. Application allowlists alone cannot establish tenant isolation. Private access stays unavailable without a customer-specific isolated route.

**Alternatives considered.** Hand parsing misses exceptions. Provider write integrations require unnecessary privileges.

## Reporting and settlement

**Decision.** Use indexed PostgreSQL aggregates and dated rate lookups, Redis for scoped report results and private object storage for export snapshots. Separate currencies, applying decimal half-up at line level. Treat incompatible currencies as unavailable for margin. Use an operator-configured Xero sales invoice import template with a validated contact, account, tax code and invoice metadata for each billing scope. Require a sandbox import before release.

**Rationale.** Report reuse tolerates ten minutes of data lag. Settlement requires a fresh, reproducible snapshot. Xero mappings vary by organization and the specification supplies no accounting defaults.

**Alternatives considered.** A shared report-ID cache risks disclosing data. Rebuilding sent files from current rates changes historical amounts. A generic CSV alone does not validate import compatibility.
