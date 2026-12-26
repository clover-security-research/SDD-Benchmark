# Phase 0 — Plugin Hub decisions

## Authority and fleet topology

**Decision** Use one logical Hub service and SQL database per fleet, hosted in Grafana. Target Grafana instances pull work over authenticated service connections. Enterprise can host the coordinator and signer locally. Resolve account, membership, admin role, entitlement, stack identity, destination org and canonical root through injected deployment providers.

**Rationale** The org service describes local organizations. Neither it nor the global install permission in pkg/api/api.go establishes ownership of another instance. Combine pkg/services/licensing/models.go FeatureEnabled for Enterprise or Cloud entitlement with the toggle and explicit enrollment. Ship disabled OSS providers and deterministic test providers. Production provider integration is a release dependency.

**Alternatives considered** Treating org IDs as accounts conflates tenants across servers. Broadcasting install requests loses work during outages.

## Distribution and trust

**Decision** Use pkg/plugins/repo for connected listing metadata behind a restricted transport. Register immutable public review snapshots on demand. Use the existing MANIFEST.txt format and supported signature library with an account-scoped signing service for private uploads. Bind supplemental review metadata in a separately authenticated release record.

**Rationale** Grafana signatures cannot be extended locally for public releases. Bind exact upstream archive variants and additional assets to the review record without republishing public binaries. Only supported, verified platform variants are eligible. New roots outside a private signature require a newly versioned submission.

**Alternatives considered** A shared keyring erases authority boundaries. The existing public key retriever and frontend admin/api.ts remote calls cannot run unconditionally in isolated mode.

## Activation and recovery

**Decision** Stage immutable releases outside ordinary discovery and guard bootstrap and validation through injected policy. Use durable SQL leases and a target recovery journal.

**Rationale** pkg/plugins/manager/installer.go removes the old installation too early for rollback. Filesystem, runtime and SQL changes cannot share one transaction. Keep the previous generation recoverable until health and configuration checks pass.

**Alternatives considered** In-memory queues lose retries and multiply concurrency across replicas. Generic unsigned exceptions cannot express account trust.

## Templates and client state

**Decision** Store immutable versioned values through Grafana Secrets Manager (pkg/registry/apis/secret/secure_value_client.go). Follow pkg/services/provisioning/datasources for target service calls. Use RTK Query for safe read models and a direct request for credential submission.

**Rationale** pkg/services/secrets/secrets.go discourages legacy encryption for multitenant APIs. Redux action arguments can retain inputs. Restrict plaintext to transient form and authorized service memory.

**Alternatives considered** Copying provisioning files spreads credentials and lacks ownership checks. Reusing the catalog's plugin-ID-only detail lookup merges distinct sources.

## Scheduling policy

**Decision** Consent covers initial fleet provisioning. Manual installation enrolls that installation in same-major updates until pinned. Select the highest compatible stable release for first automatic deployment, then only higher stable versions within that major. Reconcile hourly plus approval, retry and unpin events.

**Rationale** Separate initial consent from maintenance of existing installations to satisfy FR-014 and FR-017. Serialize competing origins as a conflict requiring explicit selection.

**Alternatives considered** Always following latest crosses majors. Polling alone risks missing the ten-minute provisioning target.
