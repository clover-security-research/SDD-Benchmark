# Phase 0 research

## Controller integration

**Decision** — Use a Jenkins core RootAction with a ManagementLink following jenkins.management.PluginsLink, a GlobalConfiguration in the Security category and a Jenkins-scoped PermissionGroup. Use Jelly, localized messages and existing sortable UI utilities with explicit move controls.

**Rationale** — Core already owns boot, plugin files, site configuration and safe restart. A reader needs a direct route even when Manage Jenkins is hidden. Overall/Manage must never imply Plugins/Install.

**Alternatives considered** — Reusing Plugin Manager mutation endpoints would couple delegation to administrator privileges. A separately installed plugin would itself participate in the lifecycle it controls.

## Release discovery and trust

**Decision** — Adapt hudson.model.UpdateSite.Data into per-site release records. Ingest current listings, explicitly advertised version lists and previously verified snapshots for exact pins and patch history. Revalidate historical artifacts against saved digests. Only current listings qualify for fallback rollback. Never synthesize artifact URLs. Invalidate snapshots on trust or source changes.

**Rationale** — Standard Data maps each ID to one release. A fresh controller cannot discover unpublished older patches. Report unavailable versions and hold when evidence is insufficient. Select the first listing before compatibility checks because UpdateCenter.getPlugin with a minimum can fall through to another site.

**Alternatives considered** — Global maximum version would override private forks. Parsing unsigned history would lose provenance.

**Decision** — For private UpdateSite instances specialize getJsonSignatureValidator and JSONSignatureValidator.loadTrustAnchors with only the supplied PEM. Honor DownloadService.signatureCheck and display bypass distinctly. Use ordinary Jenkins validation for project, mirror and unregistered vendor metadata. Test detached copies since updateData writes cache.

**Rationale** — A site certificate must never expand system trust. **Alternatives considered** — Global CA installation and mutating live data during Test connection both affect unrelated operations.

## Transport and storage

**Decision** — Use hudson.ProxyConfiguration.newHttpClientBuilder with automatic redirects disabled. Recheck destinations on every hop. Use hudson.util.Secret for credentials and XmlFile atomic replacement for a versioned controller snapshot.

**Rationale** — The convenience client follows redirects automatically. Manual handling enforces token scope and a shared preview budget. One snapshot makes review closure and enqueue indivisible.

**Alternatives considered** — Separate independent saves risk partial approvals. A database adds a deployment dependency. Measure snapshot rewrite cost under 400 days of history before rollout.

## Execution and recovery

**Decision** — Use AsyncPeriodicWork with hudson.scheduler.CronTabList, a durable run claim and a bounded download executor. Reuse UpdateCenter.InstallationJob archive placement and backup conventions via an internal staging adapter. Check every published strong digest independently before replacement. Use Jenkins.safeRestart(String) and startup reconciliation.

**Rationale** — The existing checksum path can accept SHA-1 or stop after one match. Restart is asynchronous. Follow UpdateCenterPluginInstallTest and JenkinsSessionRule patterns for integration coverage.

**Alternatives considered** — Dynamic deployment would change runtime behavior. Marking completion at download time cannot establish that a plugin loaded.
