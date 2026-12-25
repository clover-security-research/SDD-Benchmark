# Phase 0 research

## Account boundary and permissions

**Decision** Use a new deployment adapter for authenticated account membership, stack directory, account administration, target authorization and authenticated dispatch. Enterprise can configure a single account with a local stack and explicit destination org. Cloud supplies the directory and remote executor. Default OSS providers deny access. Combine pkg/services/licensing entitlement, pluginHub feature toggle and account switch. Allow entitled admins to bootstrap the switch through account settings while disabled.

**Rationale** Grafana org IDs cannot identify a fleet. In pkg/services/pluginsintegration/pluginaccesscontrol the admin evaluator accepts write OR install. Check ActionInstall specifically at the destination and register separate submit and curate grants.

**Alternatives considered** Using org admin as account admin or reusing the plugin admin page gate would conflate unrelated privileges and exclude ordinary readers.

## Distribution and execution

**Decision** Adapt pkg/plugins/repo listing metadata and pluginsintegration/keyretriever for connected public trust. Keep public bytes upstream until review or installation fetches them transiently. Use a dedicated restricted transport for all Hub requests. For private builds use an account signing provider producing Grafana-compatible signed MANIFEST.txt with signed asset metadata. Keep signing handles in a server-side keystore. Verify with isolated keyrings using existing signature primitives.

**Rationale** pkg/plugins/manager/signature/manifest.go permits absent origins. Hub needs mandatory private origin matching. The manager installer removes an old copy before replacement and loader/loader.go can skip individual plugins without a top-level error.

**Alternatives considered** Ordinary install and global unsigned exceptions cannot guarantee rollback or mandatory trust. Separate managed directories and explicit registration checks preserve both. Disable connected providers before constructing refresh jobs in isolated mode.

## Durable work and credentials

**Decision** Use SQL transactions, durable target rows and leases across replicas. Use pkg/services/datasources/service with stable org-scoped UIDs and SecretsService.EncryptJsonData for separately stored template secrets. Mirror pkg/api/datasources.go SecureJsonFields on reads.

**Rationale** Service updates preserve omitted secrets. Database ownership survives process loss and permits account-wide limits.

**Alternatives considered** In-memory fanout loses pending work. Provisioning files would spread credentials and complicate retries.

## Presentation and measurement

**Decision** Add a member route alongside public/app/features/plugins/admin/routes.tsx with RTK Query and Grafana UI. Register metrics once via promauto.With(reg) following contribute/backend/instrumentation.md. Compute cohort results from durable timestamps.

**Rationale** Separate routing preserves existing admin checks. Pending ages change without completion events.

**Alternatives considered** Extending admin-only navigation hides previews. Per-account labels have uncontrolled cardinality and completed-only histograms hide failed deployments.
