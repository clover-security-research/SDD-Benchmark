# Phase 0 decisions

## Collaborative content
**Decision** — Register a leaf node in shared/editor/nodes/index.ts with RepairPlugin for IDs. Keep values outside Y.js. Transform an export-only copy in server/models/helpers/DocumentHelper.tsx for single and tree exports.

**Rationale** — Refreshes must leave revision history and editor attribution untouched. Community PDF is gated, so feed the existing supported PDF renderer static HTML and retain edition checks.

**Alternatives considered** — Updating ordinary table cells creates collaborative writes. A browser-only widget disappears in offline output.

## Transport and consent
**Decision** — Extend server/utils/fetch.ts and requestFilteringAgent with opt-in per-hop policy and safe logging. Require equivalent enforcement at resolving proxies or fail closed. Use existing @fast-csv/parse and bounded JSON parsing. Extend plugins/google with separate spreadsheets.readonly consent and IntegrationAuthentication storage.

**Rationale** — Global fetch preferences cannot express team boundaries. Login consent cannot establish delegated range approval. Encrypted model fields support replacement without returning credentials.

**Alternatives considered** — Browser requests expose credentials. A general Google login scope unnecessarily broadens sign-in.

## Scheduling and storage
**Decision** — Add a five-minute TaskInterval, exhaustive stagger map entry and timer in server/services/cron.ts with no additional stagger. Use Bull tasks and durable PostgreSQL snapshots with Redis.ephemeralClient coordination.

**Rationale** — Existing timers run hourly and daily. Durable bindings let manual tables pin older successes across cache loss. Personalized background jobs require a previously verified active reader with continuing access.

**Alternatives considered** — Per-document timers duplicate work across replicas. Redis-only results lose manual snapshots. Refreshing as the job owner violates identity isolation.

## Trust and portability
**Decision** — Require an independently authorized server binding on each document and block. Revalidate restored references. Encode portable Markdown metadata in a versioned comment immediately before the static table.

**Rationale** — Collaborative input and imports are editable. Neither can prove grant ownership. Standard Markdown readers still display rows.

**Alternatives considered** — Trusting copied IDs delegates access implicitly. A custom directive alone loses offline readability.
