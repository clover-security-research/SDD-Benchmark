# Research

## Existing audit system and compatibility

- **Decision** — Reuse the action catalog, request attribution, scoped audit UI and export foundations. Add a versioned compliance representation and explicit error-returning capture path alongside legacy recording. Keep existing legacy output, routes and retention semantics when compliance is off. Mark pre-enablement rows as legacy and keep them out of compliance queries, streams and verification.
- **Rationale** — `models/audit/audit_event.go` already persists actor and target snapshots, but its JSON lacks a stable ID and outcome. `services/audit/event.go` logs write errors without returning them. `modules/setting/audit.go` defaults legacy capture to disabled and legacy retention to 30 days. A separate compliance policy can default to 180 days without changing existing installations. GitHub provides the 180-day prior art. [GitHub enterprise audit log](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/accessing-the-audit-log-for-your-enterprise)
- **Alternatives considered** — Retroactive backfill would infer scope, outcomes and safety for historical data. Replacing the legacy routes would break existing consumers.

## Mutation boundaries and coverage

- **Decision** — Use `db.WithTx` for transactional changes. For Git, filesystem and external changes, commit a sanitized operation intent before attempting the side effect and record the outcome separately with the same operation ID. Use deterministic reconciliation against authoritative state after an interrupted completion and expose unresolved outcomes. Inventory privileged entry points and failure paths by action and actor in the implementation.
- **Rationale** — The existing notifier and request context provide attribution, but post-success notifications cannot prevent a mutation after an audit write fails. Denials and failed attempts require distinct recording outside rolled-back transactions. GitLab's typed event catalog provides prior art for explicit coverage. [GitLab audit event development guide](https://docs.gitlab.com/development/audit_event_guide/)
- **Alternatives considered** — Router-only capture misses non-HTTP entry points and authoritative outcomes. A post-commit hook alone leaves mutations without durable evidence.

## Query, routing and transport

- **Decision** — Resolve current permissions at request time and filter by immutable capture-time org IDs. Use SQL keyset pagination and a durable per-destination outbox, following existing graceful worker and cron conventions. Verify TLS and policy at save and dial, and reject all HTTPS redirects. Use write-only secrets and bounded batches.
- **Rationale** — Site and org receivers can recover independently and deduplicate using event IDs, consistent with GitLab's instance and group streams. GitHub starts its enterprise stream at enablement. [GitLab instance streams](https://docs.gitlab.com/administration/compliance/audit_event_streaming/) · [GitLab group streams](https://docs.gitlab.com/user/compliance/audit_event_streaming/) · [GitHub enterprise streaming](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise)
- **Alternatives considered** — In-memory queues lose delivery obligations on restart. Existing webhook workers are a lifecycle reference, but generic webhook settings do not define the compliance destination policy or retention coordination.

## Integrity custody

- **Decision** — Use a versioned SHA-256 chain and an independently operated append-only HTTPS witness with signed receipts and a trusted head. Configure witness identity, credentials and verification key through operator-managed settings outside the Gitea admin UI/API. Seal the verified prefix through a checkpoint worker. Require an acknowledged witness manifest before purging protected history.
- **Rationale** — An administrator who can alter application storage could rewrite an entirely local chain or hide its latest checkpoint. Independent custody binds sequence, content and continuity. A lagging witness produces a visibly unverified tail and blocks protected purges until it catches up.
- **Alternatives considered** — Local hashes or an adjacent database table lack independent custody. A synchronous remote write for each event would couple all transactional changes to witness availability without eliminating cross-system crash recovery.

## API names

- **Decision** — Use the existing REST conventions under `/api/v1/admin/audit` and `/api/v1/orgs/{org}/audit` and document payloads in the contract.
- **Rationale** — The feature spec references PRD namespaces, but the PRD itself is absent from this checkout. The proposed namespaces follow the existing site and organization API mounts.
- **Alternatives considered** — A separate API or a single endpoint taking arbitrary scope would diverge from the existing permission and routing structure.
