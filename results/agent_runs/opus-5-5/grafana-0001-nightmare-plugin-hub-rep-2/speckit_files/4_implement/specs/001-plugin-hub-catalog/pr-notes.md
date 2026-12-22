# Plugin Hub — PR notes

Nothing has been committed or pushed. Per AGENTS.md "Human Review Gates", a human must review and
approve these changes before any `git push`. The changes split into separate backend and frontend
PRs (plan.md § Delivery plan).

## Backend PR (BE-1 … BE-5)

**Title**: Plugins: Add Plugin Hub private plugin catalog (backend)

Summary:

- New `pluginHub` feature toggle (experimental) and `[plugin_hub]` config section with startup
  validation. Plugin Hub is active only when the toggle, the `pluginhub` license feature and the
  config are all valid.
- New App SDK app `apps/pluginhub` (`pluginhub.grafana.app/v0alpha1`). Kinds: CatalogEntry,
  SigningKey, ArtifactSource, HubSettings, ConfigTemplate, Installation, StackSettings. Admission,
  decision subresources, review, sign, installslot, materialize, reapplytemplate, publiclistings.
  Read-path visibility filtering and secret redaction.
- `pkg/registry/apps/pluginhub`: gated installer, fixed roles (reader, publisher, curator,
  account-admin), authorizer with audit of every denied write.
- Trust core in `pkg/services/pluginsintegration/pluginhub`: SSRF-safe fetcher (allowlist,
  dial-time IP checks, redirect checks, size limits), archive limits, account-keyring verifier
  (`private` level only, root URL prefix match, external assets), fixtures generator.
- `pkg/plugins`: optional `SignatureVerifyingSource`, `PluginInstaller.AddVerified`
  (verify-before-swap), `ExternalAssets` manifest field + exported parse/verify helpers. Existing
  callers see no behaviour change.
- Hub plugin source (loads only `active` entries from `install_path/.hub/state.json`, never unsigned,
  keeps loading when the gate is off).
- Stack agent: install/uninstall, dependencies, public delegation, reconciler (≤15m), pins,
  revocation, key removal, auto-provisioning with install slots.
- Audit (`pluginhub.audit` logger) and `grafana_pluginhub_*` metrics.
- Wire regenerated (`make gen-go`), feature toggles regenerated, App SDK codegen.
- Tests: unit tests per package, security acceptance suite, audit coverage, secret leak scan,
  `TestIntegrationPluginHub*` API tests (enabled-path tests skip without an Enterprise license).
- Docs: `docs/sources/administration/plugin-management/plugin-hub/_index.md`.

Reviewer focus (AppSec pre-GA, research.md R3–R6, R10–R13): fetcher, archive, hubverify, source,
`AddVerified`, authorizer and template secret handling.

## Frontend PR (FE-1 … FE-3)

**Title**: Plugins: Add Plugin Hub pages (frontend)

Summary:

- `public/app/features/plugins/hub`: catalog, entry detail/install, submit, review queue/review,
  account settings (keyring, sources, internal IDs), stack settings (pins, disabled banner,
  auto-provision). Mounted behind `config.featureToggles.pluginHub` with permission guards.
- Hand-written RTK Query client in `public/app/api/clients/pluginhub/v0alpha1` following the
  generator's conventions; regenerate once the OpenAPI snapshot exists.
- Reason-code → message map, e2e selectors (`PluginHub` group), Playwright spec
  (`plugin-hub` project; skips without an Enterprise backend and fixture env vars), en-US strings.
- Plugin metadata and secrets are rendered as text only; secrets only as "Configured".

Ships after the backend PR.

## Known follow-ups

- Real Kubernetes watch for the agent (currently a 5-second poll + reconcile ticker).
- HA replicas without shared `install_path` (product decision).
- Public listing metadata (`name`, `type`, `orgName`) needs `pkg/plugins/repo` to expose it.
- Remote-mode account plane wiring for stack-plane handlers (pin validation, re-apply template).
- OpenAPI snapshot and generated RTK client require a licensed build to produce.
- `pluginHub` toggle has no OpenFeature/React generation; the route uses a lint-suppressed
  `config.featureToggles` check.
