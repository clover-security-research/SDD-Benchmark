# Support Center research

## Scope, roles and collector compatibility

**Decision.** Preserve the instance routes in `pkg/services/supportbundles/supportbundlesimpl/api.go` and introduce a separate active-organization route family. Resolve scope once from the route and authenticated identity and carry it through enumeration, collection, storage and rendering. Intersect fixed-role actions with the instance policy or active-org grant. Keep the Enterprise reader role delegable.

**Rationale.** Existing registrations in `models.go` grant the same action names under both admin policies. Granting a new organization writer the same actions without a resource check would expose the instance list. Existing collector callbacks return one file and lack explicit organization identity. Adapt old callbacks as instance-only; require explicit scope and safe-output registration for new multi-file collectors. Change plugins and folder-stats at their owning services to query by organization before aggregation.

**Alternatives considered.** Filtering a global response in React leaves direct routes exposed. Inferring instance scope from an omitted body field would change legacy automation when an admin has both permissions.

## Storage and scheduling

**Decision.** Add SQL migrations and transactional state in Grafana's existing database. Stream bounded archive chunks independently of list metadata. Backfill the org-0 supportbundle KV namespace by UID, retaining timestamps, legacy state, bytes and download name. Detect age from stored content, independent of today's settings. Use additive tables and idempotent import; keep the legacy path active until every serving replica supports cutover, reconcile legacy writes before enabling the new writers. Preserve the existing usage counter baseline.

**Rationale.** The current store deserializes all archives to list their metadata. Its mutex protects only one process. The existing service starts work in an untracked goroutine and exits its cleanup loop after one tick. Durable job identity, fenced claims and a continuous cleanup loop survive replica replacement without publishing duplicate effects.

**Alternatives considered.** Local archive files require sticky routing. An object store or new queue would add a deployment dependency for SQLite users.

## Recipe trust and delayed sharing

**Decision.** Use Go's Ed25519 verification and a reviewed RFC 8785 implementation tested against conformance vectors. Resolve a unique fingerprint in the applying scope using trusted key material. Ship the verified Grafana Labs Support public key as a release input. Return the scheduled share secret once to the applying browser and activate its reserved digest at successful completion.

**Rationale.** Verifying an ordinary JSON reserialization can reject valid signed input across implementations. Reserving the digest reconciles delayed activation with the one-time URL contract. Server-side reconstruction of the original URL is unnecessary.

**Alternatives considered.** Storing recoverable tokens in run history exposes signed-out access to every reader of that history. A static process-wide logger filter cannot implement organization-authorized changes.
### Connectivity evidence and network policy (FR-07–09)

- **Decision.** Factor the scoped resolution and plugin-context construction used by `pkg/api/datasources.go` into the existing service path and invoke the same plugin `CheckHealth` once per target. Extend the query-only capture seam in `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go` to health calls. Add a bounded, sanitized recording mode to `pkg/infra/httpclient/harcapture`. Tee a response prefix without changing downstream read/close behavior. Record DNS, actual peer address, timing and TLS chain at transport time. External plugin processes need an opt-in SDK/IPC result carrying bounded sanitized exchanges. A header alone cannot transfer a Go context across processes. Preserve the actual health result and mark unavailable evidence for uninstrumented plugins, non-HTTP checks and early failures. Use organization-qualified paths for colliding instance-wide UIDs; return the actual archive member path in each summary row.
- **Rationale.** The existing HAR path buffers whole bodies and preserves credentials. Support Center needs text-only sanitized evidence, at most 65,536 response bytes per exchange, and a row even when there is no response. Bound concurrency across targets to meet the four-target preview budget.
- **Alternatives considered.** A parallel GET against each source URL would test a different path. A fresh HTTP client for extra endpoints would bypass instance settings. Use the configured provider, proxy and effective outbound validator, validating initial and resolved redirect destinations before each hop. Stop before redirect 11, cap each GET and its entire redirect chain at 15 seconds and validate all input before accepting the job.

### Disclosure and logging (FR-04, FR-10–13, FR-21, FR-23)

- **Decision.** Add a mandatory policy boundary before compression in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`. Admit only registered safe member paths and collector-specific schemas, project explicitly safe fields, recursively mask setting keys matching password/secret/token/key with exactly nine asterisks, and omit unclassifiable free text and binary bodies. Normalize all copies of URLs, redirects, cookies, headers, query strings, errors and bodies before serialization. Generate clipboard commands exclusively from sanitized request fields with shell-safe quoting and credential placeholders. For older archives lacking evidence-policy metadata, preserve authorized legacy download and require a verified sanitized derivative before preview or public access.
- **Rationale.** Existing collectors supply arbitrary byte slices and the archive may subsequently be age-encrypted. One audited publication boundary covers file previews, downloads and public shares. Log filtering must precede formatting: attach trusted org context, retain a bounded replica-local ring of formatted events admitted at effective levels, and snapshot up to the configured line limit with only attributable tenant records or explicitly safe instance events. Include building replica identity in basic.json. Expand logger filtering in `pkg/infra/log/log.go` for both existing and newly created logger objects. Resolve overlapping overrides deterministically (latest applicable active override, falling back to configured level). Only org-aware logger paths with reliable trusted attribution may accept org recipes.
- **Alternatives considered.** Tailing a host log misses console-only deployments and loses provenance. Post-hoc pattern matching on arbitrary logs cannot establish tenant ownership. Applying an organization override to the global logger changes other organizations' logging.
