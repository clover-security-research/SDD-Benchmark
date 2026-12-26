# Phase 0 Research: Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions, so every open point was decided here. The Technical Context has no
remaining NEEDS CLARIFICATION. Decisions that change or narrow something the spec says are marked **[departs]** and
repeated in the plan's "Open items".

Findings are from reading the repository at the planning commit; file references are to that state.

---

## R1. What a "stack" is in this codebase **[departs]**

- **Decision**: A stack is one Grafana instance (all replicas sharing a database), identified by
  `[environment] stack_id` when set, otherwise the constant `local`. Installations, pins and the auto-provisioning
  choice are per instance. Organizations within an instance share them.
- **Rationale**: The plugin registry holds one version per plugin ID per process; files live in one plugins path;
  `POST /api/plugins/:id/install` is authorised with `ac.UseGlobalOrSingleOrg` and the `plugins:install` action has
  no scope. Per-organization install or pin could not give two organizations different versions or keep one
  organization's install from loading code for the other, so FR-017 ("affect only the stack it is made on") would be
  false in practice.
- **Alternatives considered**: (a) Organization = stack as the spec assumes — rejected as unimplementable for
  pinning and misleading for install. (b) Per-organization "enablement" on top of instance-level install (as app
  plugins do through plugin settings) — rejected: adds a second concept the spec does not ask for and still cannot
  pin per organization.
- **Consequence**: The template-created data source is the one organization-scoped artefact; see R16.

## R2. API style

- **Decision**: Legacy REST handlers under `/api/plugin-hub`, registered through `routing.RouteRegister` from the
  Hub service, documented with swagger annotations (`make swagger-gen`).
- **Rationale**: The spec fixes a `plugin-hub` area with action-style operations (submit, approve, install, pin).
  The existing install API it sits beside is legacy REST. Write-only secrets and state transitions are awkward as
  declarative resources.
- **Alternatives considered**: New kinds in `apps/plugins` (`plugins.grafana.app`) — rejected for now: that app's
  install sync is experimental (`pluginInstallAPISync`), its resources are namespaced per stack/org whereas the
  catalog is account-scoped, and status-subresource transitions would need custom admission logic for the same
  result.

## R3. Account topology: catalog authority and member stacks

- **Decision**: Each instance has `[plugin_hub] account_id`. If `catalog_url` is empty the instance is the account's
  **catalog authority**: it stores the catalog, keyring, hosts and designations and serves all lifecycle APIs. If
  `catalog_url` is set the instance is a **member stack**: lifecycle and trust-management APIs are disabled (404),
  it pulls a snapshot of approved/revoked entries, public keys and hosts into its own tables every 60 s (jittered),
  and it asks the authority for an install lease before each Hub install. Protocol in
  [contracts/stack-sync.md](./contracts/stack-sync.md).
- **Rationale**: Instances do not share storage. Pull keeps verification local to each stack (the stack checks
  signature, digest and sources itself, FR-019), needs only outbound HTTPS from the stack, works in isolated
  networks, and gives the authority one place to rate-limit (FR-025) and collect per-stack outcomes.
- **Alternatives considered**: Authority pushes installs into stacks — rejected (inbound access and admin
  credentials for every stack). Shared external database — rejected (not how stacks are deployed). Single instance
  only — rejected (FR-025 and SC-002 become empty).
- **Failure behaviour**: A member that cannot sync keeps its last snapshot, installs nothing new (no lease), keeps
  running what is installed, and surfaces a staleness warning. Revocations therefore reach a member within one sync
  interval when connected.
- **Trust**: The authority is the account's root of trust; a member trusts it over TLS, authenticated by a
  per-stack token whose hash is stored on the authority. Enrolment is an account-admin action.

## R4. Feature gate

- **Decision**: One function, `gate.Enabled(ctx)`, true only if the `pluginHub` toggle is on **and**
  `licensing.Licensing.FeatureEnabled("pluginHub")`. All routes are always registered behind a middleware that
  returns 404 when the gate is closed; the reconciler does not start; the key resolver consults only Grafana keys;
  nav items and frontend routes are hidden. The toggle is added to `featuremgmt/registry.go` as experimental,
  owner `grafanaCatalogSquad`, with `LegacyGo` and `LegacyFrontend` generation.
- **Rationale**: FR-001/FR-002. Registering routes unconditionally avoids a restart-order dependency on toggle
  evaluation and gives a uniform "does not exist" answer.
- **Note**: `OSSLicensingService.FeatureEnabled` always returns `false`, so OSS builds exercise the feature only in
  tests (with `licensingtest`). Already-installed account-signed plugins stop verifying when the gate closes
  (no account keys are consulted), which is the same outcome as a revoked key; this is stated in the docs.

## R5. Account isolation

- **Decision**: Every Hub table carries `account_id`. The store can only be obtained as `store.ForAccount(id)`, and
  every query it builds includes the account predicate; there is no unscoped query API. Entries are addressed by a
  random UID, never a sequential ID. A lookup that misses for any reason, including a different account, returns
  the same not-found error and the same 404 body.
- **Rationale**: FR-003 and the cross-account edge case. In the authority model one database normally holds one
  account, but a hosting platform may co-locate accounts, and the manifest's `signedByOrg` binding (R14) needs an
  account identity anyway.
- **Alternatives considered**: Rely on "one database per account" — rejected: not testable and not guaranteed.

## R6. Submission

- **Decision**: `POST /entries` takes `{artifactUrl, template?}` only. The server fetches the artifact (R11),
  stages and verifies it (R12, R14), and derives everything else — plugin ID, version, type, backend flag,
  signature level, key fingerprint, SHA-256 digest, size, parsed manifest, review summary — from the verified
  content. Nothing descriptive is accepted from the submitter. Staged content is deleted afterwards; only metadata
  is stored. Failures are returned as a fixed reason code plus a short fixed message (FR-022), never the fetch
  error text or response body.
- **Rationale**: FR-007 ("never a value supplied by the submitter"), FR-004, FR-022.
- **Uniqueness**: unique index on `(account_id, plugin_id, version)`; a duplicate is a 409 (FR-006).

## R7. Private identifiers versus public and built-in plugins

- **Decision**: A submission is refused when its plugin ID (a) is a core/bundled plugin in the registry, (b) is
  installed locally with a signature in the Grafana trust domain, or (c) exists on grafana.com — checked through
  `repo.Service` unless the deployment is isolated; any answer other than "found" or a clean "not found" fails
  closed. For later collisions: a Hub install refuses if the ID is present in the registry from a non-account
  trust domain; the legacy `POST /api/plugins/:id/install` and `/uninstall` refuse with 409 when the ID has a Hub
  installation. In the UI, private entries have their own route and badge and are never merged into a public
  plugin's card.
- **Rationale**: FR-008, acceptance 1.3 and 3.6.
- **Isolated deployments**: grafana.com is not consulted; public plugins are not offered through Hub there, so the
  substitution risk is limited to locally installed plugins, which check (b) covers.

## R8. Review view and comparison

- **Decision**: At submission a `review_summary` JSON is stored: manifest fields, file list with digests, `plugin.json`
  excerpts (type, `backend`, `executable`, `iam.permissions`, `roles`, `routes` hosts, `dependencies`), artifact
  URL and host, asset URLs with a flag for any on a non-permitted host, template non-secret settings and secret
  field names. The comparison is computed on read against the highest approved version of the same plugin: files
  added/removed/changed, permission and route differences, backend flag change, template setting and secret-name
  differences (secret values are compared by keyed digest and shown only as "changed").
- **Rationale**: FR-011, SC-006; storing the summary means review never needs the artifact again.

## R9. Lifecycle transitions and concurrency

- **Decision**: Transitions are single conditional updates (`UPDATE … WHERE uid = ? AND account_id = ? AND status =
  'submitted'`); zero rows affected is a 409. Approval copies the artifact digest and template digest into
  `approved_*` columns. Self-approval is refused by comparing the acting identity's user ID with `submitted_by`
  before the update, for every caller including Grafana admins. Entries have no update endpoint at all (FR-009).
  Install re-reads the entry status immediately before the swap and again after load; if it is no longer approved
  the new version is unloaded and the previous one restored.
- **Rationale**: FR-005, FR-013, FR-014, "concurrent decisions" edge case.
- **Limitation**: Identity-based, see plan open item 6.

## R10. Why the existing download and install path is not reused as-is

- **Finding**: `repo.Client.downloadFile` first treats the URL as a local file path, uses a client with default
  redirect handling and no destination checks, and verifies a checksum only if one is supplied.
  `PluginInstaller.Add` extracts straight into the plugins path, and on update unloads the old version before
  loading the new one with no rollback; signature validation happens only in the loader afterwards.
- **Decision**: Hub uses its own fetcher (R11) and a new `Installer.AddVerified(ctx, pluginID, version, stagedDir)`
  that takes a directory Hub has already verified, moves it into the plugins path, loads it, and on any failure
  restores and reloads the previous version (kept aside until the new one is running). `Add` is unchanged.
- **Rationale**: FR-019, FR-020, FR-043, FR-002.

## R11. Fetch rules

- **Decision**: One `fetch.Client` for every server-side Hub request (submission, install, update, prefetch,
  assets):
  - `https` only; no userinfo; host compared exactly (lower-cased, IDNA-normalised) and port 443 unless the host
    was registered with a port. No wildcards or suffix matching.
  - Permitted set = account artifact store host (`[plugin_hub] artifact_store_url`) ∪ hosts in
    `[plugin_hub] allowed_hosts` ∪ hosts registered through the API. grafana.com is used only by the existing
    public path, never by Hub's fetcher.
  - `CheckRedirect` re-applies the full check to every hop; at most 3 hops.
  - A `net.Dialer.Control` hook checks the IP actually being connected to, after DNS resolution, so a permitted
    name cannot be rebound. Loopback, link-local (including `169.254.169.254` and IPv6 equivalents), unspecified,
    multicast and the instance's own listener addresses are always refused. Private, unique-local and CGNAT ranges
    are refused unless the host is registered with `internal = true`. **[departs — stricter than FR-021]**
  - No environment proxy: with a proxy the dial-time check would inspect the proxy, not the destination.
  - Streaming SHA-256 while writing to a 0600 file under `<data>/plugin-hub/quarantine/`; hard byte cap; idle and
    total timeouts.
  - The artifact-store bearer token (`artifact_store_token`) is attached only when the request host equals the
    store host, including after redirects.
  - Callers receive a reason code only.
- **Rationale**: FR-020–022, SC-009, the redirect and rebinding edge cases. The same dial-time pattern exists in
  `apps/provisioning/pkg/repository/url_validator.go` (pre-resolve check); the dial hook is used here because it
  closes the resolve/connect gap.
- **Alternatives considered**: Validate the URL and resolve before dialling — rejected (rebinding). Reuse
  `repo.Client` — see R10.

## R12. Staging, archive safety and assets

- **Decision**: Verification happens in `<data>/plugin-hub/staging/<random>/`, outside every plugins path.
  Extraction reuses `storage.FS` (already `os.Root`-confined with symlink re-checks) extended with limits: total
  unpacked bytes, file count, per-file size, enforced while copying (not from zip headers). After extraction:
  account-only signature verification (R14), which already fails on unlisted files and digest mismatches.
  Additional assets are an optional signed manifest field (`assets`: path → URL). Each asset path must also appear
  in `files`; the asset is fetched with the same client, compared with its digest in `files`, and written into the
  staged tree, after which the standard "every listed file present and matching, no unlisted file" check covers it.
  An asset on a non-permitted host is not fetched; at submission it is flagged in the review summary and the
  submission is rejected because the staged tree cannot be completed. Any failure removes the staging directory.
- **Prefetch**: "Warming" means placing the digest-verified archive in the quarantine cache on a stack that will
  install it. Cache entries are keyed by digest, re-hashed on use, never extracted or served before the install
  flow verifies them, and garbage-collected by the reconciler.
- **Rationale**: FR-019, FR-022–024, unsafe-archive and extra-asset edge cases.

## R13. One reconciler for convergence, auto-provisioning and updates

- **Decision**: A background service on every replica computes, per Hub-managed plugin ID, the desired version and
  applies it through the install flow:
  - pinned → the pinned version (never changed; if revoked, keep and warn);
  - otherwise → the highest approved version with the same major as the installed one, never lower than installed;
    if the installed version is revoked and nothing eligible exists, keep and warn;
  - opted in to auto-provisioning and not installed → the highest approved version of each plugin approved after
    opt-in (no installed major to respect);
  - installation recorded in the database but missing or different on this replica's disk → install it (this is
    what makes a manual install converge across HA replicas).
  Interval `[plugin_hub] update_check_interval` (default 10 m), plus a nudge on approve/revoke/install events. Every
  action goes through fetch → verify → `AddVerified`, so failures leave the running version in place (FR-043).
  Members obtain a lease first (R3). Crossing a major version happens only through an explicit install request.
- **Rationale**: FR-025, FR-040–044; one code path keeps "applies every check in FR-018 to FR-024" true by
  construction.
- **Version ordering**: semantic versioning with `github.com/Masterminds/semver/v3` (already a direct dependency);
  entries whose version is not valid semver are installable manually but never auto-update targets.

## R14. Trust domains and the signature calculator

- **Finding**: `signature.Signature` looks up `manifest.KeyID` through one `plugins.KeyRetriever` and, if the
  signature verifies, trusts the manifest's own `signatureType`. grafana.com today signs `grafana`, `commercial`,
  `community`, `private` and `private-glob` manifests with Grafana keys. Root URLs are checked only when present.
- **Decision**: Introduce `plugins.TrustedKeyResolver`, returning the key **and its trust domain** (`grafana` or
  `account`). The Grafana domain is the existing key store/static key; the account domain is fed by an
  `AccountKeySource` interface declared in `pkg/plugins` and implemented by Hub's keyring (injected with Wire; a
  no-op when the gate is closed).
  - Resolution: Grafana keys first, by key ID as today. Account keys are looked up only if no Grafana key has that
    ID, and are matched by key ID **and** full fingerprint after parsing. If an ID exists in both domains, or in
    two account keys, verification fails closed. Account key registration refuses IDs present in the Grafana
    domain.
  - Grafana domain: behaviour unchanged for all five existing signature types (FR-002, FR-028 first sentence).
  - Account domain: the result is valid only if `signatureType` is exactly `private`, `signedByOrg` equals the
    account ID, `rootUrls` is non-empty and matches the instance URL exactly (no glob), the key is `active` or
    `retired` (not `revoked`), plus all existing file checks. Anything else is `invalid`. The resulting
    `plugins.Signature` carries `TrustDomain: account`.
  - Hub's own verification (submission, install, update) uses an **account-only** resolver, so a Grafana-signed
    artifact can never become a private entry, and submission additionally requires the key to be `active`.
  - Grafana key refresh keeps writing only to the Grafana key store.
- **Rationale**: FR-027–029, FR-031, signature-level and key-collision edge cases. A manifest gains nothing by
  naming a key: it must be validly signed by that key, and the key's domain — not the manifest — bounds the level.
- **[departs / interpretation]**: FR-028's "private plugins … only against account keys" is applied to Hub private
  entries and account-signed plugins. Pre-existing grafana.com-signed `private`/`private-glob` plugins keep working
  (FR-002) and are shown as verified by Grafana.
- **Alternatives considered**: Store account keys in the existing key store — rejected (one trust group). A new
  signature type value — rejected (the spec fixes `grafana`, `commercial`, `private`).

## R15. Account keys and signing

- **Decision**: Keys are OpenPGP (Ed25519), the format the manifest verifier already uses. Two origins: `managed`
  (generated on the authority; private key encrypted with `secrets.Service`, never returned by any endpoint, no
  export) and `imported` (public key only, for customers signing in their own pipeline). States: `active` →
  `retired` → `revoked`, or `active` → `revoked`; revoked is final. Signing is
  `POST /signing/sign {plugin, version, files, rootUrls}` → clear-signed `MANIFEST.txt`. The server fills
  `signatureType: private`, `signedByOrg`, `keyId`, `time`; the caller cannot. It refuses IDs that are public,
  built-in, or (if any internal designations exist) reserved by them for another purpose. It signs digests supplied
  by the caller and never receives plugin files, so signing a legacy first-party plugin needs no rebuild (FR-030).
  Signing requires `plugins.catalog:sign` and is audited with the digest of the signed file list.
- **Key revocation and running plugins**: revoking a key nudges the reconciler, which re-verifies account-signed
  plugins and unloads those that no longer verify, without deleting their files. This is the emergency-removal path
  the spec names; it needs the installer's existing unload step exposed to Hub. Revoking an *entry* does not unload
  anything (spec assumption).
- **Internal designation** (FR-033): a per-account list of plugin IDs, seeded from `[plugin_hub]
  internal_plugin_ids` and editable by account admins. It labels and filters, and it is never consulted by the
  signature validator or the unsigned-plugin authoriser.
- **Isolated deployments**: `[plugin_hub] isolated = true` makes the key retriever behave as if
  `public_key_retrieval_disabled` were set (FR-032) and disables Hub's grafana.com lookups and usage stats.
- **Rationale**: FR-030–033 and the PRD §6.4 departure already recorded in the spec.

## R16. Shared configuration templates

- **Decision**:
  - Shape mirrors a data source: `name`, `url`, `access` (fixed to `proxy`), `basicAuth`, `basicAuthUser`,
    `jsonData`, and write-only `secureJsonData`. Accepted only when the verified `plugin.json` type is
    `datasource`.
  - Non-secret settings live in `plugin_hub_entry_template`; each secret is encrypted with
    `secrets.Service.Encrypt` and stored in `plugin_hub_entry_template_secret`. Response types have no field for
    secret values — only `secureFields: {name: true}` — so serialisation cannot leak them. Secret values are never
    passed to loggers, audit events or metrics; the request body for submit is excluded from request logging.
  - Install creates a data source through `datasources.DataSourceService` with `ReadOnly = true` and a
    deterministic UID, in the organization of the user who installed (manual) or who opted the stack in
    (auto-provisioning/update). The existing API already refuses update and delete of read-only data sources and
    never returns `secureJsonData`. Uninstall, or removal after revocation, deletes it through the service.
  - Member stacks receive template secrets only inside an install lease, sealed with `nacl/box` to the public key
    the stack registered at enrolment; the private half is stored encrypted on the member.
- **To verify during implementation**: that every data-source write path (legacy API, provisioning, and the
  Kubernetes-style data source API) honours `ReadOnly`; add a guard where one does not.
- **Rationale**: FR-034–039, SC-008.
- **Alternatives considered**: Returning secrets in the detail view as the PRD described — already rejected in the
  spec. An editable data source — rejected (FR-037: destination must not be redirectable).

## R17. Metrics and usage stats

- **Decision**: Prometheus collectors registered once in the Hub service constructor following
  `contribute/backend/instrumentation.md`: counters for submissions, decisions, installs and fetch refusals with
  bounded labels (`outcome`, `trigger`, `reason`); gauges for entries by status, update lag (seconds since approval
  of the newest eligible version, max over installations) and pin coverage (pinned / installed). No `plugin_id` or
  `version` labels. Usage stats (`stats.plugin_hub.*`) are registered with `usagestats.Service` only when not
  isolated. No plugin content, URLs or secrets in either.
- **Rationale**: FR-048, AGENTS.md metrics rule.

## R18. Audit

- **Decision**: `audit.Recorder` writes one row to `plugin_hub_event` and emits one `auditing.Event` through
  `auditing.FromContext(ctx)` for each action in FR-047, with actor, plugin, version, stack, outcome and — for
  security refusals — a reason code. The detail payload is built from an allow-listed struct, never from request
  bodies. Member stacks record locally and forward outcomes in their report call.
- **Rationale**: FR-047, SC-010; plan Complexity Tracking explains why both sinks.

## R19. Permissions

- **Decision**: Actions and fixed roles in [contracts/rbac-and-settings.md](./contracts/rbac-and-settings.md).
  `plugins.catalog:submit`, `plugins.catalog:curate` and the existing `plugins:install` are independent. Trust
  management (`plugins.catalog.trust:read|write`) and signing (`plugins.catalog:sign`) are separate actions, in a
  fixed role granted only to Grafana Admin. Reading approved entries needs only a signed-in user. All evaluated
  globally, as `plugins:install` is today.
- **Rationale**: FR-045, FR-046, FR-030.

## R20. Frontend

- **Decision**: New feature folder `public/app/features/plugins/hub/` with an RTK Query slice; the existing Browse
  page gains private entries as a separate data source for the list with a trust badge ("Verified by Grafana" /
  "Verified by your account"); private entries open a Hub details page, never the public details page. Secret
  inputs use `SecretInput` from `@grafana/ui` (set / reset, never pre-filled). The approve dialog and the curator role description
  state that approval lets the plugin's code, including backend code, run on every stack that installs it
  (FR-016). All strings through `@grafana/i18n`. Routes and nav items appear only when the toggle and license are
  on and the user has a relevant permission.
- **Rationale**: FR-016, FR-036, acceptance 3.6; AGENTS.md frontend patterns.
