# Phase 0 research

## Authority and presentation

**Decision** Use a Stapler RootAction, Security-category GlobalConfiguration and Jenkins-scoped Plugins/Install implied by ADMINISTER. Use localized Jelly following core/src/main/resources/hudson/PluginManager and Jupiter WebClient tests following test/src/test/java/hudson/PluginManagerTest.java.

**Rationale** Independent endpoint checks support readers and SystemRead auditors even when navigation is hidden. Use canonical security-realm user IDs for ownership and votes.

**Alternatives considered** Extending Manage or exposing PluginManager handlers would couple delegation to unrelated privileges.

## Source identity and versions

**Decision** Merge existing UpdateCenter site IDs with private records in catalog order. Preserve legacy relative order on import. Insert private sites before project, keeping converted sites in their slot where possible. Select ID before version. Use VersionNumber ordering and leading numeric major.minor for patch eligibility, including vendor suffixes.

**Rationale** hudson.model.UpdateSite.Data maps each ID to one Plugin. Retain previously verified descriptors per site and trust generation for exact and compatible selection while that site still lists the ID. Also ingest explicit version listings when supplied (see contract). Only current listings qualify for remote rollback. Revalidate availability and digest. No guarantee of historical coverage on first fetch.

**Alternatives considered** Guessing archive URLs or using UpdateCenter.getPlugin across sites loses provenance. Treat a failed higher priority refresh as blocking if its ownership cannot be excluded. Never reuse stale trust after a certificate or location change.

## Transport and trust

**Decision** Use ProxyConfiguration.newHttpClientBuilder with automatic redirects disabled and newHttpRequestBuilder per allowed HTTP(S) hop. Apply controller restrictions before connection, including resolved addresses and redirect targets. Scope Secret query injection to the configured repository origin and path subtree, stripping credentials before redirect resolution. Never attach stored credentials to arbitrary previews. Use a private UpdateSite adapter with updateData and getJsonSignatureValidator(String) backed by JSONSignatureValidator.loadTrustAnchors returning only that PEM anchor. Respect DownloadService.signatureCheck and report bypass explicitly.

**Rationale** UpdateSite.updateDirectlyNow(boolean) builds its own URL. Override that path for controlled retrieval. Keep ordinary project and mirror trust intact. Treat unregistered URL metadata as review input only.

**Alternatives considered** Global trust-store additions would trust a private signer elsewhere. Per-hop timeouts alone cannot enforce a total preview deadline.

## Execution and durability

**Decision** Resolve dependencies before scheduling jobs. Share package-local UpdateCenter.verifyChecksums and installation file handling through a narrow hudson.model bridge with staged files and dynamic loading off. Inspect PluginWrapper.getBackupVersion and validate the backup before PluginDowngradeJob. Match refreshed Warning component and isRelevantToVersion against candidates.

**Rationale** UpdateSite.Plugin.deploy recursively resolves dependencies outside catalog order. Transient jobs cannot provide retention or atomic voting. Use serialized XmlFile commits and a durable audit outbox.

**Alternatives considered** Direct deploy, a separate database and per-job restart each violate ordering, deployment simplicity or batch behavior. Use controller cron and safeRestart for lifecycle integration.
