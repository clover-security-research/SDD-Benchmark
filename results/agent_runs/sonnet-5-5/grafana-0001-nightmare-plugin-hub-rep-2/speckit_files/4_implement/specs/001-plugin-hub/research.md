# Phase 0 Research: Plugin Hub

All Technical Context items are resolved; there are no open NEEDS CLARIFICATION items. Decisions below build on the spec's *Assumptions & Decisions*.

## D1. Where to enforce level-bound key trust
- **Decision**: Add a `LevelKeySet` in `pkg/plugins/manager/signature` and have manifest verification pick the key set from the manifest's declared `signatureType`: public keys for grafana/commercial/community, account keyring for private/private-glob. A key that is looked up in the wrong set fails verification.
- **Rationale**: The loader already owns verification, so every load path (startup, install, update, prefetch validation) gets the guarantee. This satisfies FR-021/FR-022 and covers the cross-level scenarios in US3.
- **Alternatives**: Check in the Hub service only (rejected: it would leave loader paths unprotected); merge keys into a single ring with a "level" tag (rejected: that is the PRD's flaw, since one sync bug leaks trust).

## D2. Internal-plugin list
- **Decision**: Do not extend `UnsignedPluginAuthorizer`, and add no internal-ID bypass. Provide a CLI/UI "sign with account key" guidance path.
- **Rationale**: FR-023. An ID-scoped bypass is reusable by any author.
- **Alternatives**: A per-stack allowlist (rejected: still an unsigned-load path).

## D3. Artifact source enforcement
- **Decision**: A single `artifact.Fetcher`. The allowed source is determined by entry origin (public → configured Grafana plugin repo URL; private → account artifact store from account config; else → admin-registered hosts). The entry's declared URL is only a path/identifier and is validated against the resolved source. The fetcher uses a custom `net.Dialer.Control` that rejects loopback, link-local, metadata (169.254.169.254, fd00:ec2::254), private and unspecified addresses after DNS resolution, so it is safe against DNS rebinding. `CheckRedirect` re-applies the host and IP rules and caps hops. Response size and total time are capped. A registered host may only reach internal addresses if the admin registered that exact host and flagged it internal.
- **Rationale**: FR-012/013/016, SC-003. IP checks at connect time (not resolve time) prevent rebinding. Reusing the same fetcher for prefetch gives identical rules.
- **Alternatives**: Hostname-only allowlist (rejected: rebinding, redirects); a proxy-based egress policy (kept as an optional deployment hardening, not a substitute).

## D4. Archive integrity and unpack
- **Decision**: Reuse `repo.Client.Download` + `pkg/plugins/storage` extraction, adding strict checks: reject any entry whose cleaned path escapes the plugin dir, symlinks pointing out, and files absent from the signed manifest. Unpack to a temp dir, verify the manifest signature and every checksum, then atomically rename. Failure removes the temp dir and leaves the previous version in place.
- **Rationale**: FR-014/015/038; "no partial installation".

## D5. Storage
- **Decision**: SQL tables through `sqlstore` migrations, every query filtered by `account_id` (and `org_id`/stack where relevant), with a unique constraint on `(account_id, plugin_id, version)` to enforce duplicate rejection. Approval uses a conditional update (`WHERE status='submitted'`) so only one concurrent approval succeeds.
- **Rationale**: Repo convention. Gives atomic single-winner approval (edge case) and enforces account isolation at the query layer (SC-004).
- **Alternatives**: Unified storage / app SDK resources (rejected: heavier, with a compatibility burden, for a relational domain with transactional approval needs).

## D6. Template secrets
- **Decision**: Secret fields are encrypted via `secrets.Service` on write and stored as ciphertext. API DTOs have no secret value field, only `{name, isSet}`. Template diffs compare secret *presence* and a keyed digest only, never values. Logging and audit use a redaction helper, and a test scans serialised responses for the secrets. Applying a template creates a new datasource through the datasource service with `secureJsonData` and fails on name collision (the user chooses skip or rename).
- **Rationale**: FR-031/033, SC-002.

## D7. Auto-provisioning, updates and the limiter
- **Decision**: An event on approval enqueues installs for opted-in stacks. A per-account limiter (semaphore plus FIFO queue) bounds concurrency (default 5, `[plugin_hub] max_concurrent_installs`). The update checker is a periodic background service patterned on the existing plugins auto-update service, restricted to approved, non-revoked versions within the installed major version and honouring stack-level over account-level pins. Revocation cancels in-flight installs through context cancellation.
- **Rationale**: FR-017/026/035–038. Tests use `testing/synctest`.

## D8. Permissions
- **Decision**: Three independent RBAC actions: `plugins.hub:submit`, `plugins.hub:curate`, `plugins.hub:install`. Pinning account-wide and keyring management require the account-admin action `plugins.hub:admin`. No fixed role bundles curate with admin. Separation of duties is enforced in the service (submitter ≠ approver) and not only in RBAC. Read access follows org membership.
- **Rationale**: FR-005, FR-039.

## D9. Audit
- **Decision**: A small `audit.Recorder` interface called from the service layer, with a typed event struct that cannot hold secret values. It writes to Grafana's existing audit mechanism in Enterprise builds, and to the structured log otherwise.
- **Rationale**: FR-040. A typed struct prevents free-form leakage.

## D10. Metrics
- **Decision**: Counters/gauges with labels limited to `result` and `signature_level`/`origin`. No plugin ID or stack labels. Update lag is a histogram.
- **Rationale**: `contribute/backend/instrumentation.md` cardinality rules.

## D11. Gating and air-gap
- **Decision**: Routes and background services are registered only when `pluginHub` is on and licensed. In custom-source mode (`[plugin_hub] public_catalog_enabled=false`) no public listing or telemetry request is made.
- **Rationale**: FR-041/043, SC-011.

## D12. Frontend
- **Decision**: Extend `features/plugins/admin` using RTK Query and RTL tests. The template viewer renders secrets by name with a "set" badge. All text is rendered through React, with no `dangerouslySetInnerHTML` on manifest or entry content.
- **Rationale**: Repo patterns and XSS prevention.
