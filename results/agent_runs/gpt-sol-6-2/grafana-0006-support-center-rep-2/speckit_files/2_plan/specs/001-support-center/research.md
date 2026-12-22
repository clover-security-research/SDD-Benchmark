# Research · Support Center

## Service and upgrade

**Decision** — Extend `pkg/services/supportbundles` and its registry and preserve the old server surface. Use the same collector IDs and archive format. Give legacy records an instance scope, preserve their identifier and timestamps, and restrict legacy artifacts to authorized downloads.

**Rationale** — The existing `supportbundlesimpl/api.go` accepts collector lists and serves UID downloads. `store.go` stores compressed bytes inside a JSON record under the `supportbundle` KV namespace and uses a process-local mutex. Old archives lack the provenance needed for new viewer and share guarantees.

**Alternatives considered** — A replacement API would require changes to existing automation. Retrofitting a sanitized manifest onto historical archives would require establishing provenance that those archives lack.

## Durable state and scheduling

**Decision** — Use Grafana SQLStore migrations and transactions. Store modest binary chunks separately from bundle metadata and keep a gated legacy KV reader for lookup, list and expiry cleanup until the old records age out. Deploy schema support before enabling new writes across upgraded replicas. Use persisted due times, short leases and guarded commits for jobs.

**Rationale** — The existing database is available to SQLite and HA deployments. Separating metadata plus file manifests from chunks keeps listing cheap and supports bounded-memory streaming above 25 MB. A SQL mutation on the parent bundle can serialize share creation and cleanup consistently across database engines.

**Alternatives considered** — Local files require shared storage. A new object store or queue adds a deployment dependency. A KV count with the existing process mutex fails under multiple writers.

## Connectivity and redaction

**Decision** — Reuse the standard backend datasource health path with requester and current-org lookup, and capture only within supported server-owned transports. Use a dedicated policy-enforced GET client for operator-approved extra endpoints. Persist sanitized, allowlisted artifacts after scope filtering. Represent unavailable capture fields explicitly.

**Rationale** — The existing health flows in `pkg/api/datasources.go` and `pkg/api/datasources_k8s.go` define the request validation and access rules to reuse. The existing `pkg/infra/httpclient/harcapture` records raw bodies and headers and the plugin capture middleware targets queries. Use a dedicated bounded health capture. Plugins may perform their own upstream I/O beyond Grafana's transport. Their health result can still be collected without manufacturing an exchange. Per-hop destination and resolved-address enforcement protects the server boundary and takes precedence over user or recipe input. Positive admission for headers, body fields and log attributes reduces accidental credential disclosure.

**Alternatives considered** — A second probe for every datasource changes health semantics. Global HTTP interception cannot reliably separate simultaneous org traffic. Storing raw artifacts for on-read redaction exposes the original bytes to persistence and download paths.

## Signed recipes and runtime logging

**Decision** — Use a versioned, strict JSON envelope with RFC 8785 canonical payload bytes and Go Ed25519 verification. Verify on review and apply. Use a transactional run record and schedule at most one bundle. Maintain a replica-local logging projection of persisted active overrides with a startup cutoff and an org-attributed logger allowlist.

**Rationale** — The signature must bind the complete instruction set including publisher, expiry and scope. The log projection can restore configured or prior levels independently of request lifetime and observe stops from any replica. Existing process-wide named filters can be used for instance runs. Org runs need a context-aware level gate on explicitly org-isolatable logger paths.

**Alternatives considered** — Signing arbitrary JSON serialization requires publisher and server serializer agreement. Applying on verification removes review. Process-global logging filters cannot enforce org isolation. Broadcast-only delivery loses restorable status and pending bundle work on failure.

## Access and presentation

**Decision** — Preserve the fixed reader and writer role identities, add share permissions and a publisher writer, and enforce resource scope in the service. Share through a separate signed-out UI, with a URL fragment carrying the one-time bearer link and an explicit authorization header on file requests. Keep existing Grafana React routes, Grafana UI components, i18n and backend client conventions.

**Rationale** — Current RBAC middleware establishes action access but the existing bundle lookup is global. Service checks protect all member routes. Using a fragment and header keeps the secret out of URL paths and referrers. A streaming browser download initiated with the header must be validated above 25 MB.

**Alternatives considered** — Route-only checks cannot distinguish org ownership. Query or path tokens expose secrets to standard request logging. A share session cookie would add lifecycle and cross-link session state.
