# Phase 0 research and decisions

## Release discovery

**Decision** — Adapt hudson.model.UpdateSite.Data into a catalog index. Accept standard plugins[id] and, when supplied, a verified companion plugin-versions.json with plugins[id][version] records. Require complete release metadata or join by exact ID and version. Track last observed releases for history only. Use VersionNumber for ordering and leading numeric major.minor for patch membership, including vendor suffixes.

**Rationale** — Data.plugins holds one release per ID. A latest-only feed cannot establish availability of older releases. Report unavailable versions explicitly. Fixtures for simultaneous releases must publish both.

**Alternatives considered** — Guessing archive URLs or using historical observations as current listings would undermine withdrawal and checksum checks.

## Sources and previews

**Decision** — Use ProxyConfiguration HTTP clients with automatic redirects disabled. Recheck permitted HTTP(S) destinations and resolved addresses on every hop, including artifact URLs. Bind connections to validated destinations or require equivalent enforcing proxy controls. Deny local and private vendor destinations absent explicit controller allowance. Scope private tokens to configured repository origin and path, stripping before redirects and reinjecting only inside scope. Use Secret and never persist authenticated URLs. Override UpdateSite.getJsonSignatureValidator and JSONSignatureValidator.loadTrustAnchors for isolated PEM trust. Respect DownloadService.signatureCheck and report bypass explicitly.

**Rationale** — Shared anchors or global authentication would change project and mirror behavior. Vendor metadata is request evidence only. Bind approval to selected artifact SHA-256 or published strong digest and metadata, require fresh review on mismatch. Reject unverifiable vendor artifacts. For direct archives compute digest during bounded preview.

**Alternatives considered** — Global site registration, executing wrapper JavaScript and unbounded archive extraction violate isolation or preview limits. Parse recognized wrappers as data only. Bound decompression and manifest parsing too.

## Installation and recovery

**Decision** — Share checksum and backup replacement logic with hudson.model.UpdateCenter.InstallationJob through an internal helper in hudson.model. Stage through the catalog transport, disable dynamic loading and use Jenkins.safeRestart(String). Evaluate UpdateSite.Warning.isRelevantToVersion for matching IDs independently of UI dismissals.

**Rationale** — UpdateSite.Plugin.deploy requires Administer and recursively chooses dependencies. Catalog resolution must control every version and source. Startup verification accounts for asynchronous restart.

**Alternatives considered** — Calling deploy under SYSTEM would redo resolution. Upload mode bypasses normal checksum handling. Neither supports this contract.

## Controller integration

**Decision** — Follow jenkins.security.UpdateSiteWarningsConfiguration for Security category placement. Use an extension-backed RootAction, Jenkins ACLs, XmlFile snapshots and AsyncPeriodicWork with CronTabList. Use a named java.util.logging logger under jenkins.pluginCatalog.audit alongside dedicated durable audit events. Collect administrator counts from partner authorization inventories at rollout boundaries.

**Rationale** — Core has no universal administrator enumeration across external realms or dedicated generic audit API in this checkout. A Jenkins log recorder can capture the named logger. One serialized controller store makes the second approval atomic.

**Alternatives considered** — Counting local User records misses realm groups. Separate request and queue files require transaction recovery. No new database, scheduler or frontend framework is needed.
