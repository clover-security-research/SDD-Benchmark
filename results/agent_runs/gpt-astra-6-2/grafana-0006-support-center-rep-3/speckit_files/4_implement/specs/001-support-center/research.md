# Support Center research

## Compatibility and archive storage

**Decision.** Keep the original HTTP download and collectors-list create contract. Read old org-0 KV records through a compatibility adapter for instance-authorized users. New writes use additive Grafana SQL tables for metadata and bounded binary chunks. List projections exclude bytes. A historical archive without a redaction manifest is download-only.

**Rationale.** In `pkg/services/supportbundles/supportbundlesimpl/store.go` the `supportbundle` namespace stores JSON with base64 archive bytes and lists by decoding every value. Its mutex protects only one process. Separate metadata, content and transactional grants support large archives, cross-replica access and atomic deletion. Preserve the legacy usage count when combining statistics.

**Alternatives considered.** Replica-local files require affinity. A new object service burdens SQLite deployments. Rewriting legacy KV rows during upgrade risks breaking old readers and ticket URLs.

## Authority and collection

**Decision.** Resolve an immutable scope at the authenticated route. Use a common collector policy for manual and recipe requests. Supply explicit org and requester context to each collector. Adapt existing single-item collectors and add multi-file output for connectivity. Use org-filtered projections for mandatory basic information and shareable diagnostics.

**Rationale.** The registry in `pkg/services/supportbundles/interface.go` distinguishes forced selection from UI defaults but accepts only context and returns one file. Existing fixed roles use unscoped action strings. Granting org admins those actions alone would widen access to existing instance routes. Check both action and resource scope on every path.

**Alternatives considered.** Filtering a completed global archive or trusting a client-provided org ID would put tenant isolation after data access. A replacement API would break callers.

## Capture and disclosure

**Decision.** Observe actual health calls using request-scoped capture in participating HTTP transports. Keep normal plugin checks for non-HTTP and opaque plugins. Record their outcome and explicit unavailable evidence. For external HTTP plugins, propagate an opt-in diagnostic context and return sanitized exchanges through a compatible plugin interface. Require plugin-side transport coverage before claiming complete HTTP capture for a plugin. Use structured, bounded log capture after effective level selection and before output fan-out. Classify org and explicitly shareable instance events before formatting.

**Rationale.** A plugin health reply cannot reconstruct the exchanges made in a separate process. Replaying a synthetic request can diagnose a different route. Blindly tailing a replica log loses attribution. A final file-policy pass before compression gives viewers, downloads and cURL the same disclosure boundary.

**Alternatives considered.** Process-wide traffic recording could capture unrelated tenants. Pattern matching alone cannot safely classify opaque bodies. Omit unclassifiable fields/content, retain availability and truncation indicators.

## Trust, overrides and delayed sharing

**Decision.** Use Go Ed25519 verification with an RFC 8785 implementation validated against published vectors. Sign the canonical recipe payload excluding the detached signature. Compile the built-in publisher from a release-provisioned public key, with distinct fixture keys for tests. Treat authentic production key material as a release input. Reject ambiguous key IDs, duplicate object keys, unsupported steps and unsafe scope before changing state.

**Rationale.** Ordinary JSON marshaling is insufficient for canonical signatures. Separate verification from Apply so the user can review effects. Persist run intent and deadlines in SQL. Each replica reconciles overlays from active runs. Record replica process generations present at Apply so a restarted process starts at configured levels while surviving replicas continue their overrides. An org override requires an org-aware logger with filtering before the ordinary threshold drops events.

**Alternatives considered.** Global level mutation cannot isolate an org. Persisting a plaintext token for a delayed status card violates hash-only storage. Instead reserve a link at completion with a freshly generated random digest, discarding its token. At the applying user's first reveal, atomically replace that digest with the hash of a fresh random token and mark revealed. Return that token exactly once. Competing polls lose the compare-and-swap. Expiry stays anchored to issuance. A lost response requires revocation and a new link.

## Concurrency and rollout

**Decision.** Serialize share mutation, cleanup and deletion on the bundle via a transactional version update with retry. Lease pending work and publish via fenced updates and unique run-to-bundle identity. Switch UI, policy and routes together, preserving separate legacy storage access. Keep migrations additive through mixed-version operation.

**Rationale.** SQL works with the existing three dialects. A worker may retry collection after a crash, but only one bundle and share can become visible. Bounded labels and structured service events keep identifying information out of metrics.

**Alternatives considered.** Per-process timers, locks and link counts fail when a second replica handles a request. Enabling org grants while old handlers remain reachable would let those handlers skip scope checks. Activate expanded grants only once every serving replica supports the scoped handlers. Revert grants before routing to legacy binaries on downgrade.

## Integration evidence

The normal flow in `pkg/api/datasources.go` builds plugin context and calls CheckHealth. Extend the middleware in `pkg/services/pluginsintegration/clientmiddleware/` for that operation. Existing `pkg/infra/httpclient/harcapture/` is unsuitable for sensitive diagnostic capture because it can retain full bodies. Observe reads without consuming or changing the plugin's response stream. Bound the text prefix at 64 KiB and obtain DNS/timing/TLS from the actual transport where available.

For additional endpoints compose `pkg/infra/httpclient/httpclientprovider/`, the configured data proxy host/port allowlist used in `pkg/api/pluginproxy/ds_proxy.go` and the instance request validator. Apply destination checks at each redirect and at connection establishment consistently with the instance policy and proxy. The OSS validator alone imposes no restriction. Use a 15-second whole-request deadline and at most ten redirects. Reject out-of-policy initial selections during validation and report a blocked redirect as a failed check.

The folder collector in `pkg/services/folder/folderimpl/` uses org 0 today. Parameterize its query and the plugin settings query before selecting rows. Keep instance output formats. Extend the Go nav tree and TS nav entries together. Shared pages need an anonymous shell without signed-in boot data.
