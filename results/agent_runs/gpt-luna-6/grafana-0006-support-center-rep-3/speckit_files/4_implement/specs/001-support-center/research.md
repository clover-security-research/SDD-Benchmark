# Research: Support Center

## Decision: Extend the existing support-bundles service and UI

**Rationale**: Grafana already has a support-bundles service in `pkg/services/supportbundles/` and `pkg/services/supportbundles/supportbundlesimpl/`, an API rooted at `/api/support-bundles`, and a browser feature in `public/app/features/support-bundles/`. Collector registration is used by existing service packages. Reusing those surfaces preserves current scripts and places bundle controls in the existing access-control and navigation flows.

**Alternatives considered**: A new independent support-center service or new top-level UI. Rejected because it duplicates an existing capability and adds service boundaries the specification does not need.

## Decision: Preserve the legacy create request while adding explicit scope

**Rationale**: The current POST body is `{ "collectors": ["..."] }`; the frontend and API are already coupled to that shape. Keep it valid. New UI clients send `scope` explicitly. For older requests without scope, retain instance-wide behavior for Grafana-admin callers, while the authenticated organization context determines org scope for organization administrators. Enforce scope on the backend and reject unauthorized instance-scope requests.

**Alternatives considered**: Replace the body or endpoint with an incompatible scope-specific route. Rejected because FR-005 explicitly requires existing scripts to continue working without changing collector-selection data.

## Decision: Use SQL for lifecycle metadata and shared KV for archive bytes

**Rationale**: The current store at `pkg/services/supportbundles/supportbundlesimpl/store.go` stores bundle metadata and archive bytes together in shared KV and has only a node-local in-process collection goroutine. Organization filtering, indexed ownership, atomic enforcement of three active share links, renewable expiry, and durable recipe schedules need transactional/queryable metadata and shared work claims. Keep archive bytes in shared KV, which is already used for bundles and works without an external service; migrate or read legacy records through a compatibility adapter.

**Alternatives considered**: Keep all state as one KV object. Rejected because concurrent link creation and HA/restart recovery need atomic state transitions and efficient claims. Store archive bytes in new SQL blob columns. Rejected for this plan because the existing shared KV archive path avoids moving large payloads and retains current archive compatibility.

## Decision: Bound concurrent checks to meet the default bundle time goal

**Rationale**: The existing collector loop is sequential. Run independent data-source and endpoint checks through a bounded worker pool with per-check deadlines so one slow check does not serialize all other results or block the one-minute success target under normal conditions. The overall collection timeout remains the existing service bound.

**Alternatives considered**: Execute every check serially or start an unbounded goroutine per source. Serial execution can violate SC-001 when several health checks are slow; unbounded fan-out risks resource exhaustion.

## Decision: Use durable work records and shared claims for collection and recipe schedules

**Rationale**: `supportbundlesimpl.Service.create` currently starts work in a goroutine local to one node, and periodic cleanup is also node-local. A persisted state/lease plus atomic claim and expiry allows any HA node to resume pending bundle generation and delayed recipe actions after process restarts. Use Grafana's background-service lifecycle and server-lock/claim patterns.

**Alternatives considered**: Keep goroutines/timers and add retries. Rejected because work can be lost on restart or duplicated across nodes.

## Decision: Add a dedicated outbound diagnostic client and redact before persistence

**Rationale**: Existing `pkg/infra/httpclient/harcapture/` captures request URLs, headers, cookies, and full bodies without redaction or the required 64 KB bounds; its documentation scopes it to experimental admin diagnostics. `pkg/services/validations/oss.go` does not enforce an SSRF policy, and redirect validation does not itself block private IP ranges. Apply strict initial URL, redirect, DNS-resolved address, and dial-time checks to user-supplied endpoint probes. Keep data-source health checks on the existing configured plugin health-check path so legitimate internal data-source targets remain supported; capture their exchanges with limits and redaction, but do not convert arbitrary submitted endpoints into datasource requests. Enforce timeout, redirect, and body limits for user-supplied probes. Redact headers/cookies, URL userinfo/query parameters, structured secret-like fields, and response bodies before archive persistence, viewer access, archive download, or cURL output.

**Alternatives considered**: Reuse existing HAR capture as-is or assume existing datasource validation blocks private addresses. Rejected because it can serialize credentials/full response bodies and does not guarantee a rebinding-safe public destination.

## Decision: Model archive encryption explicitly and reuse age

**Rationale**: Existing support-bundle code already uses `filippo.io/age` X25519 recipients. Persist a per-bundle encrypted flag alongside metadata and gate browser inspection and anonymous access using that flag; authenticated downloads continue using the current `.tar.gz.age` archive format.

**Alternatives considered**: Infer encryption from filename/content or use a second archive format. Rejected because metadata is authoritative and the spec retains `.tar.gz` as the sole archive format (with `.age` when encrypted).

## Decision: Verify recipes with Ed25519 and a versioned canonical JSON payload

**Rationale**: The repository has no existing Ed25519 recipe verification path. Ed25519 is available in Go's standard library, supports public-key verification without storing private signing keys in Grafana, and maps to the trusted-publisher model. Use a versioned JSON schema, RFC 8785 canonicalization for signature bytes, key IDs/fingerprints, expiry checks, and a strict allowlist of supported actions. Persist org- and instance-scoped trusted publishers. Seed Grafana Labs Support's pinned public key from a release-managed key source; private signing material remains outside Grafana.

**Alternatives considered**: Trust any syntactically valid recipe or store signing secrets on the Grafana instance. Rejected because recipes can change logging and schedule diagnostic network requests; the trust boundary must be explicit and verification-only.

## Decision: Add a bounded runtime log override manager

**Rationale**: The current logger setup has no general service for changing Grafana log levels at runtime; findings show only component-specific logger APIs such as xorm's `SetLevel`. Configuration edits and restart-based changes violate FR-019. Add a narrow manager at the Grafana logger/filter boundary for supported log targets, persist each target's previous effective level and expiry, and restore on expiry, stop, and startup reconciliation.

**Alternatives considered**: Edit `grafana.ini`, restart Grafana, or assume a general `SetLevel` function exists. Rejected because config/restart is prohibited by the spec and no such general API is present. Recipe validation must reject unsupported targets/levels before applying any action.

## Decision: Extend current access control and the frontend feature toggle

**Rationale**: Existing fixed roles define `support.bundles:{read,create,delete}` and are restricted to Grafana administrators by default `support_bundles.server_admin_only=true`. Extend actions/grants to support organization administration, publisher management, and separate instance-level operations, retaining server-side org checks. When `supportCenter` is available, organization administrators receive the required org-scoped permissions by default; keep `server_admin_only` for the legacy instance-wide workflow. The current UI is at `public/app/features/support-bundles/`, routes/nav are gated by `supportBundlesEnabled`, and no viewer/share/recipe screens exist. Add the required `supportCenter` entry through the feature-toggle registry/generation workflow, then bridge existing support-bundle config for compatible navigation and scripts.

**Alternatives considered**: Gate UI only or trust the current server-admin-only fixed-role configuration. Rejected because hidden frontend controls do not enforce authorization, and FR-021 requires organization-scoped default grants.

## Decision: Use Grafana's SQL migrator and Wire conventions

**Rationale**: Durable metadata needs registered migrations under Grafana's SQL-store migration conventions. Service dependency changes belong in `pkg/server/wire_core.go` / bootstrap Wire sets and generated Wire output. Frontend changes follow existing React, Redux, and route patterns. This matches repository structure and deployment practices.

**Alternatives considered**: Hand-managed schema creation or an external datastore. Rejected because they bypass Grafana's schema lifecycle and violate the no-additional-service requirement.

## Resolved assumptions and open implementation constraints

- Constitution gate: `.specify/memory/constitution.md` contains unfilled template placeholders; apply root `AGENTS.md` rules until a ratified constitution exists.
- Default server log excerpt: 2,000 lines, configurable; keep it bounded and redact before storage.
- Share tokens are random, unguessable values. Return the raw value exactly once; persist only a one-way verifier. Successful downloads renew seven-day inactivity expiry.
- Use same-origin opaque share URLs; never place bundle contents or verifier values in logs or analytics.
- Connectivity checks are diagnostics, not bundle-fatal conditions. Do not use captured responses as active HTML.
- Organization publisher keys do not flow across organizations; instance trust is checked only where instance scope is authorized.
- Recipe endpoint checks become additional checks on the recipe-created bundle. Temporary log overrides and scheduled runs must survive restart and coordinate across HA nodes.
- The Support Center toggle controls preview availability; archive encryption remains a distinct per-bundle setting derived from configured age recipients.
- Add `[support_bundles] log_lines=2000` for the server log excerpt size and `share_links_enabled=true` for the operator share-link kill switch. Disabling it blocks both link creation and anonymous use of existing links.
