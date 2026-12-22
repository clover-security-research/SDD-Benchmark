# Plugin Hub research

## Account and stack authority

- **Decision** — Place Hub domain logic in a Go service and inject edition adapters for entitlement, authoritative account membership, stack-to-account mapping, fleet delivery, audit, and usage reporting. Resolve principal scope server-side and recheck target permission at stack execution. Gate routes, navigation, and background work on entitlement, toggle, and account enablement.
- **Rationale** — Grafana organizations are local authorization scopes. An account can span installations and cannot be inferred from an organization ID. The checkout provides integration points in `pkg/services/licensing`, `pkg/services/accesscontrol`, and `pkg/server`, while edition-specific implementations are delivery dependencies.
- **Alternatives considered** — Treat an organization as an account or store fleet authority in the browser. Neither captures authoritative cross-stack membership.

## Signing, transport, and activation

- **Decision** — Use operators' existing plugin signing tooling with an account signing key and a private signed scope. Define a Hub-scoped extension of the existing manifest verifier for account keys and declared asset digests. Keep Grafana public key retrieval scoped to public verification. Introduce a per-account source registry and serve verified Hub assets from local storage. In air-gapped mode use a locally configured trust bundle and cached public metadata where available.
- **Rationale** — `pkg/plugins/manager/signature`, `pkg/services/pluginsintegration/keyretriever`, and `pkg/plugins/manager/installer.go` provide the relevant signature and install boundaries. Staging verification is needed before swapping an installed version so failure preserves the previous runtime.
- **Alternatives considered** — Expand global trusted keys or enable the global unsigned-plugin setting. Both grant authority beyond Hub. Use the current destructive update sequence unchanged. That cannot guarantee rollback.

## Persistence, credentials, and reconciliation

- **Decision** — Store catalog and trust metadata in the account control plane, immutable packages in registered artifact storage, and runtime state per stack. Use Grafana SQL storage and migrations for self-managed metadata, with edition-provided equivalents behind the same service contract. Store template credential references through account-scoped Grafana Secrets Manager and apply values into the data-source secure settings path. Use durable jobs, per-account leased concurrency slots, and versioned stack installation state.
- **Rationale** — `pkg/services/secrets` and `pkg/services/provisioning/datasources` already provide secure handling and provisioning patterns. Durable state makes retries and crash recovery possible across replicas.
- **Alternatives considered** — In-memory queues and credentials in plugin settings. They cannot provide durable retries or appropriate credential isolation.

## Catalog and rollout

- **Decision** — Extend the plugin administration frontend with origin-aware Hub views and RTK Query. Use on-demand public installation, private approval-triggered reconciliation, and explicit origin switches and major upgrades. Define release gates in terms of preview, Enterprise GA, and phased Cloud enablement.
- **Rationale** — The existing plugin admin routes and permissions make catalog integration discoverable. Private approvals have an account-level rollout signal while public entries are federated.
- **Alternatives considered** — Rehost the public catalog or automatically switch origins on ID collision. Both change the distribution and trust model.
