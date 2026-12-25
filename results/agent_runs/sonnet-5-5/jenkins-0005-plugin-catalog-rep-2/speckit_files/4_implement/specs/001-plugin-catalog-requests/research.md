# Research: Plugin Catalog & Self-Service Plugin Requests

All decisions were made without a human reviewer, based on the spec and the existing code.

## D1 — Where the code lives
- **Decision**: New package `jenkins.plugincatalog` inside the `core` module.
- **Rationale**: It needs package access to `UpdateCenter`, `UpdateSite`, `PluginManager` and `Jenkins`. The spec says the feature ships in this repository. Core already hosts comparable features (`jenkins.security.UpdateSiteWarningsConfiguration`).
- **Alternatives**: A new Maven module (more build and BOM overhead, no isolation gain). A bundled plugin (cannot add a core permission group cleanly).

## D2 — Permission model
- **Decision**: New `PermissionGroup` "Plugins" with `Install`, implied by `Jenkins.ADMINISTER` (not by `MANAGE`), scope `JENKINS`. Admin-only actions require `ADMINISTER`; read views require `READ` or `SYSTEM_READ`.
- **Rationale**: Matches the `PluginManager.UPLOAD_PLUGINS` pattern and the FR-036 matrix. Independence from `Overall/Manage` is a requirement.
- **Alternatives**: Reusing `UPLOAD_PLUGINS` (wrong semantics, would grant uploads).

## D3 — Private sites
- **Decision**: `PrivateUpdateSite extends UpdateSite`, overriding `getJsonSignatureValidator` to trust only the site's registered certificate. Sites are held in a registry that orders them ahead of the default site. Pre-existing `UpdateCenter` sites are left in `UpdateCenter.getSites()` unchanged. Ordering is applied when resolving a plugin id (first site listing it wins).
- **Rationale**: Reuses metadata parsing, `Plugin.deploy` and dependency handling. The skip-signature system option still applies through the existing `DownloadService.signatureCheck`.
- **Alternatives**: A separate metadata parser (duplicated, riskier).

## D4 — Token storage and redaction
- **Decision**: Token stored as `Secret`, never bound back into forms (blank means keep). All URLs shown, logged, exported or audited pass through `UrlRedactor`, which strips the token query parameter by its configured name, plus userinfo.
- **Rationale**: FR-012/035/SC-011. A single choke point is testable.

## D5 — Safe preview fetch
- **Decision**: `SafeFetcher` resolves the host, rejects loopback, link-local (169.254/16, fe80::/10) and metadata addresses (169.254.169.254, fd00:ec2::254, metadata.google.internal), follows redirects manually (max 5), re-validates every hop, pins the validated address for the connection to defeat DNS rebinding, uses `ProxyConfiguration`, a 20 s total deadline and a 5 MB cap. Content is shown only for non-refused destinations: status, content type and first 2 KB. `.hpi/.jpi` is parsed from the manifest (`Plugin-Version`, `Jenkins-Version`, `Plugin-Dependencies`), and metadata through the legacy `updates.jsonp` unwrap used by `UpdateSite`/`DownloadService.loadJSON`.
- **Rationale**: FR-016–018, with the SSRF risk the spec calls out. Private-range hosts other than loopback are deliberately allowed (Artifactory use case).
- **Alternatives**: Allow-list only (conflicts with arbitrary vendor URLs).

## D6 — Window scheduling and execution
- **Decision**: `MaintenanceWindow` holds a `CronTab` spec (the same syntax as build triggers, controller time zone). A periodic task (`AsyncPeriodicWork`, 1-minute granularity) checks whether the window has fired. `WindowRunner` is guarded by one lock/state flag (FR-031). It refreshes the sites, resolves and downloads through `UpdateSite.Plugin.deploy`, then calls `Jenkins.safeRestart` only if at least one install succeeded.
- **Rationale**: Reuses `CronTab` and the UpdateCenter job machinery. "Apply now" calls the same runner.
- **Alternatives**: Quartz or a custom scheduler (a new dependency).

## D7 — Version resolution and security warnings
- **Decision**: `VersionResolver` picks the version per policy (Latest patch = same major.minor, using `VersionNumber`), checks it and its dependencies against the data in `UpdateSiteWarningsMonitor`/`UpdateSite.Data.getWarnings`, and yields *Skipped — security warning* with the advisory URL. A rolled-back entry carries a "ceiling version" that suppresses auto-upgrade until an explicit Upgrade. Dependency failures make the whole action skip with no partial install (the resolution is computed fully before any deploy).
- **Rationale**: Spec Assumptions and FR-026/027.

## D8 — Source-site change confirmation (FR-014)
- **Decision**: The queue entry state *AwaitingSourceConfirmation* is created when the resolved site id differs from the recorded installed-source site. Confirmation requires ADMINISTER, or INSTALL and not the owner of that site.

## D9 — Persistence and retention
- **Decision**: `XmlFile` per request, a single `QueueEntry` history file, and an append-only audit log (`plugin-catalog/audit.log`, one JSON line per event, `Secret`-free). Pruning runs inside the window task and daily (400 days).
- **Alternatives**: A database (not used in core).

## D10 — Machine-readable output and configuration-as-code
- **Decision**: Stapler `@ExportedBean` on `QueueEntry` serves `/plugin-catalog/queue/api/json|xml`, with redacted fields only. `CatalogConfigurationData` exposes entries, window and sites (without tokens, tokens as `Secret` setters) via standard `Describable`/`GlobalConfiguration` setters so the external JCasC plugin can attach (FR-038).

## D11 — Approval export
- **Decision**: `GET /plugin-catalog/request/<id>/export` returns JSON (and a printable HTML view), requiring Overall/Read.

## D12 — Off state
- **Decision**: The root object returns 404 and hides links while off, except read-only history after being turned off. Toggle placed in `GlobalSecurityConfiguration` (needs ADMINISTER).
