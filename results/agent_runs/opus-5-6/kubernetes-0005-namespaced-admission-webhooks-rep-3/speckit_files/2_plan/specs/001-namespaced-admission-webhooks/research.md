# Research: Namespaced Admission Webhooks

Phase 0 output. Each entry resolves a question left open by the [specification](spec.md) or raised by the existing code. No clarifications remain open.

## R1. Plugin position

**Decision**: One plugin, `NamespacedAdmissionWebhook`, implementing both phases, placed in `AllOrderedPlugins` directly after `ValidatingAdmissionWebhook` and before `ResourceQuota`. On by default, inert while the gate is off.

**Rationale**: The chain uses a single order for both phases. In the mutating phase, the plugins between `MutatingAdmissionWebhook` and this position do nothing, so namespaced mutation still runs last (FR-015). In the validating phase it runs after `AuthorizationConditionsEnforcer` and all cluster-level validators, so an object is not sent to a team until the platform has accepted it.

**Alternatives considered**:
- *Directly after `MutatingAdmissionWebhook`*: would send objects to teams before conditional authorization has completed.
- *Two plugins*: would need duplicate operator configuration and shared state, and one could be disabled without the other.
- *Merging namespaced webhooks into the existing plugins' source*: they would share the client, metrics, audit keys and reinvocation rules that the spec requires to differ.

## R2. Plugin location and reuse

**Decision**: `plugin/pkg/admission/namespacedwebhook`. Two small, behaviour-preserving exports from `k8s.io/apiserver`: the matching logic in `generic.Webhook.ShouldCallHook`, and the "apply JSON patch, return the new object" part of `callAttrMutatingHook`. Webhook entries are converted to `admissionregistration/v1` structs so the existing rule, selector, match-condition and `AdmissionReview` code can be used.

**Rationale**: `server.RegisterAllAdmissionPlugins` puts plugins in `k8s.io/apiserver` into every aggregated API server. Those servers would need cluster-wide access to Secrets to run this one. The API server hands one admission chain to built-in resources, CRDs and the aggregation layer, so a single plugin instance covers them.

**Implementation note**: a nil label selector parses as "match nothing". The conversion must set an empty `namespaceSelector`.

**Alternatives considered**: copying the matching code, which would drift from cluster-level semantics.

## R3. Reinvocation

**Decision**: `Admit` returns immediately when `IsReinvoke()` is true. When a namespaced webhook changes the object, it calls `SetShouldReinvoke()`.

**Rationale**: The second pass already reruns in-tree plugins. `MutatingAdmissionWebhook` and `MutatingAdmissionPolicy` both compare the object with their own last output and rerun their `IfNeeded` entries when it differs. A namespaced change therefore triggers them with no change to either plugin, and nothing namespaced follows (FR-015).

**Consequence**: As today, a platform mutator that did not match in the first pass is not called for the first time in the second. Cluster-level validators still see the final object. The namespaced `reinvocationPolicy` field accepts only `Never`, since `IfNeeded` could not be honoured.

## R4. Gate, API and plugin must agree

**Decision**: Serve the two configuration kinds and `AdmissionWebhookTeam` only if the gate is on, `admissionregistration.k8s.io/v1alpha1` is enabled, and the plugin is enabled. If not, do not serve them, keep the plugin inert, and log a warning naming the missing condition.

**Rationale**:
- Write checks live in the plugin. Serving the kinds without it would store unchecked configs that become active when it is re-enabled.
- The plugin's informers would never sync if the API were not served, and the plugin would then block every request.
- A warning rather than a startup error matches how other storage reports a disabled gate, and keeps `AllAlpha=true` usable without alpha APIs. Nothing is silently unenforced, because no config can be created in that state.

**Alternatives considered**: serving on API enablement alone, as the policy kinds do. Rejected for the first reason.

**Related**: Namespace deletion cannot remove objects of a kind that is not served. A config older than its namespace is therefore treated as not effective (`PredatesNamespace`), so it cannot act for the next owner of the name.

## R5. Team registration

**Decision**: A cluster-scoped kind, `AdmissionWebhookTeam`, with a team label value and a list of home namespaces, each with an optional UID. Several objects may name the same team; homes are the union. No default role other than `cluster-admin` can write it.

**Rationale**: FR-007 requires a cluster-administrator-owned record needed once per team. Label values can contain characters that object names cannot, so the value is a field. The optional UID protects against a deleted home being recreated by someone else under the same name. It is optional because GitOps may write the registration before the namespace exists.

**Evaluation**: a namespace is a home for value `v` if some registration lists it (and any UID matches), the namespace is labelled `v`, and it is not excluded. This is checked on write, and again from the informer caches per request, so removal or relabelling takes effect without touching the config.

**Alternatives considered**: a list in the operator configuration file (needs an API server rollout per team); an annotation on the Namespace (forbidden by FR-007).

## R6. Write checks and the per-namespace limit

**Decision**: Static rules and the pause time go in registry validation. Checks that need cluster state or operator settings run in the plugin's `Validate`, on the final object, using `UnconditionalAuthorizer` for the requester.

- Entries are compared by webhook name. Any difference triggers the checks for that entry only.
- "Read" means `get`, `list` and `watch`. For subresources it means `get`, because default roles do not define list or watch meaningfully there.
- A refusal based on cached data (registration, count, Service or Secret) is confirmed with a live read before it is returned, so that a registration made seconds earlier works.
- The limit of 10 is checked against live lists of both kinds. Concurrent creates can still race, so only the 10 oldest configs in a namespace (ties by kind, then name) are effective. The rest report `LimitExceeded`.

**Rationale**: Validating-phase checks cannot be bypassed by a later mutation. Without the effectiveness cap, parallel creates would defeat the limit.

**Consequence**: Lowering the limit makes the newest excess configs ineffective. A controller that injects `caBundle` changes an entry, and so needs the same access as an author.

**Alternatives considered**: a lock per namespace, which does not cover the gap between admission and storage or work across replicas.

## R7. HTTP client and destination checks

**Decision**: A dedicated `net/http` client. Before each new connection the API server resolves the name itself, checks every returned address, and dials the checked IP literal through the same egress dialer that cluster-level webhooks use. TLS still verifies the original host name.

Refused addresses, after unwrapping IPv4-mapped and NAT64 forms:

- loopback, link-local, unspecified, multicast and broadcast
- well-known metadata addresses outside link-local: `fd00:ec2::254`, `fd20:ce::254`, `100.100.100.200`, `168.63.129.16`
- the API servers: advertise and bind addresses, the `default/kubernetes` Service and its endpoints, and local interface addresses outside the Service ranges
- etcd servers, including per-resource overrides, re-resolved every minute
- operator-denied CIDRs and host patterns
- for `url` only: the Service ranges (flags and `ServiceCIDR` objects)

If any resolved address is refused, the call is refused.

**Rationale**:
- `ClientManager` returns the API server's own privileged client configuration for `kubernetes.default`, and operator credentials for matching hosts (FR-016).
- Validating the URL on write does not survive a later DNS change. With an egress proxy, the proxy would otherwise resolve the name unseen.
- Local interface addresses need the Service-range exception because kube-proxy in IPVS mode assigns every Service IP to a local interface.
- `HTTP_PROXY` is not used: a forward proxy would hide the destination. Clusters whose only route out is such a proxy cannot use `url` in alpha.

**Services**: The configured service resolver chooses the address to dial. Behind a ClusterIP the final address is chosen by the node, so the Service's EndpointSlice addresses are checked too. `ExternalName` Services are refused, because they would lead to an arbitrary host; use `url`. `kubernetes.default` is refused by name.

**URL host names**: single-label names and names whose third label is `svc` are refused with a message pointing to `service`. Lookups are absolute, so resolver search domains do not apply.

**Limitation**: The API server does not know the pod address range. Operators who need to stop `url` reaching pods directly must add that range to the denied destinations.

**Connection reuse**: transports are separate per config UID, client configuration and target host. They close idle connections after 30 s, and all are dropped when the refused set changes.

## R8. Credentials

**Decision**: Read Secrets with live `GET`s and cache them in memory for 60 s (10 s for misses). Send the token as a per-request header. Evaluate entitlement on every call and on every redirect hop.

Publication uses annotations on the Secret:

- `admission.k8s.io/webhook-allowed-hosts`: comma-separated `host[:port]`, exact match, default port 443
- `admission.k8s.io/webhook-allowed-namespaces`: comma-separated config namespaces, exact match
- `admission.k8s.io/webhook-ca-key`: optional, the data key that holds the CA bundle

**Rationale**: A Secret informer would hold every Secret in the cluster in this plugin's memory. Sixty seconds is well inside the 5-minute limit. Annotations on the Secret mean that whoever can update the Secret controls publication (FR-020). Caching the Secret, not a decision, prevents one config's entitlement from serving another (FR-021).

**Rules**:
- For another namespace's Secret, `caBundle` is refused at validation. The server is verified with system roots or the owner's CA.
- For an own-namespace Secret, the configured host needs no listing. Only redirect hosts do.
- All failures for another namespace's Secret use one message and category, whether it is missing, unpublished or lacks the key.
- One trailing newline is trimmed. A value that is not a valid header value counts as unavailable.

**Alternatives considered**: a separate grant object (another kind, and publication would not be "on the Secret itself"); wildcards in hosts or namespaces (may be added later, but could not be withdrawn).

## R9. Pod Security for exempt requesters

**Decision**: The namespaced plugin stores the Pod before and after its changes in the request's `ReinvocationContext`. `PodSecurity` implements `Admit`, which acts only on reinvocation, only when that record exists, and only when the requester is exempt by user name. It calls a new method in `k8s.io/pod-security-admission` and rejects the request if the change introduced a violation.

A change introduces a violation, at the namespace's enforced level, if either is true:

1. A check fails on the whole Pod after the change and passed before.
2. A check fails on the Pod reduced to containers and volumes that the change added or altered, and did not fail on the original Pod with all containers and volumes removed.

**Rationale**: Rule 1 alone would let a webhook replace the image of a container that is already privileged, or repoint an existing `hostPath`. In both cases the same check fails before and after. Rule 2 still lets a compliant sidecar be added to an exempt privileged Pod.

`PodSecurity` holds the exemption settings, and the second pass always follows a namespaced change. The validating phase cannot do this, because it receives new attributes without the earlier object.

**Scope**: Pods only, as Pod Security enforces only on Pods. Namespace exemptions are unaffected. A runtime class exemption counts only if the Pod already had that class.

## R10. Namespace objects

**Decision**: Cover CREATE and UPDATE of the main resource only, not `namespaces/status` or `namespaces/finalize`. After applying a webhook's patch, start from the object before the patch and copy over only permitted label and annotation keys that were added or changed. Warn with the names of discarded fields. Denials, failed calls, patch errors, match-condition errors and unsupported dry run all become a warning and an audit entry.

**Rationale**: Rebuilding from the original cannot miss a field, unlike filtering patch operations. The team label and `kubernetes.io`/`k8s.io` keys are rejected when the operator configuration is loaded, and again in the filter.

## R11. Time and concurrency limits

**Decision**:

- One 30 s context per phase covers all namespaced calls, credential reads and redirects. Webhooks not finished when it ends are failed calls with category `Timeout`, each under its own `failurePolicy`.
- Mutating calls run in sequence, ordered by config name, then config namespace, then position in the config.
- Validating calls run in parallel, at most 10 at a time per request.
- 50 in-flight calls per config namespace per API server. A call beyond that fails at once with category `CapacityExceeded`.
- Responses are limited to 4 MiB, headers to 64 KiB, patches to 10,000 operations. Compression is off.

**Rationale**: Waiting for a slot would hold request capacity, which is what the bound protects. Fifty is a quarter of the default mutating in-flight limit (200). `CapacityExceeded` is added to FR-027's categories because reporting it as a timeout would mislead the on-call.

**Constraint**: The API server ends a request after 34 s overall. If the mutating phase uses its full budget, the request can time out during validation. This also applies to cluster-level webhooks today.

## R12. Response handling

**Decision**: A rejection is always returned as 403 `Forbidden` containing the prefix and the webhook's message (1 KiB). The webhook's status code, reason, details and causes are dropped. Webhook warnings are kept, prefixed with the webhook's identity, truncated to 256 characters, and limited to 10 per call. A failed call returns 500 with the prefix, category and HTTP status.

**Rationale**: A team-chosen `409` would make the API server retry a PATCH, and `429` or `404` would change how controllers behave.

## R13. Audit records

**Decision**: One annotation per call, keyed by the call's `AdmissionReview` UID, with a JSON value:

- `call.namespaced-webhook.admission.k8s.io/<uid>`: what happened
- `annotations.namespaced-webhook.admission.k8s.io/<uid>`: annotations supplied by the webhook, up to 1 KiB

Changed paths come from comparing the object before and after, up to 50 paths and 4 KiB.

**Rationale**: Audit annotations cannot be overwritten. Index-based keys, as used for cluster-level webhooks, collide when a PATCH is retried, and the second record is dropped. That would break SC-009. Teams choose no part of any key, so they cannot imitate platform entries. Comparing objects reports real changes, including those made by a `replace` of a parent field.

## R14. Status reporting

**Decision**: Each API server keeps call results in memory and merges them into `/status` from a background worker, at most once a minute per config. `lastCallTime` is advanced only when it is more than 5 minutes old. Newer timestamps win. Effectiveness and covered count are computed identically everywhere, so they are written only when they change.

**Rationale**: No new controller is needed, and only API servers know about calls. The bound prevents a busy webhook from causing a stream of etcd writes. `lastCallTime` is therefore accurate to about 5 minutes; metrics have exact data.

**Loop safety**: writes to the two kinds are never sent to namespaced webhooks. The index ignores status-only updates.

## R15. Events

**Decision**: Emit after 3 failed calls of one webhook within 5 minutes, at most once every 5 minutes per webhook and reason. `WebhookTimeout` is used for timeouts, `WebhookCallFailed` for other categories.

**Rationale**: Meets "repeated" in FR-029. A team webhook that matches Events may itself block these; the rate bound prevents a loop, and status still records the failure.

## R16. Metrics

**Decision**: New metrics labelled by config namespace and name; none of the existing webhook metrics are touched. The paused state is a custom collector evaluated at scrape time. Counters and histograms enumerate a fixed label set, so that every series of a config can be deleted with it.

**Rationale**: `component-base` vectors have no partial-match delete. A pause ends without any API event, so a stored gauge would go stale.

## R17. Pause

**Decision**: Registry validation refuses a malformed value, or one more than 30 minutes ahead, when the annotation is set or changed. Dispatch skips the config while the time is in the future. A stored value more than 31 minutes ahead is ignored.

**Rationale**: Validation at write time gives the user an immediate error. The dispatch limit covers clock differences and objects written by other means.

## R18. Service opt-in

**Decision**: The Service carries `admission.k8s.io/webhook-allowed-namespaces`, with the same format as on Secrets. Refusals use one message whether the Service is missing or has not opted in.

**Rationale**: The Service's owner controls it, and there is one annotation to learn.

## R19. `kubectl`

**Decision**: "Support creating" (FR-026) means `create -f`, `apply` and `edit` with short names, table output and `describe`. There is no imperative generator. `kubectl admission pause` is a new command group.

**Rationale**: The cluster-level kinds have no generator either, and webhook entries are too large for flags. If a validating and a mutating config share a name, `pause` stops and asks for `nvwc/<name>` or `nmwc/<name>`, because pausing the wrong one removes enforcement.

## R20. Release version

**Decision**: Register the gate and API lifecycle as introduced in 1.39, as specified. Integration tests start the test server with `BinaryVersion: "1.39"`; unit tests set the emulation version through `featuregatetesting`.

**Rationale**: `DefaultKubeBinaryVersion` in this tree is `1.38`, and a gate cannot be enabled below the version that introduces it. Registering it at 1.38 would misstate the release. Bumping the version belongs to the release team. After the bump, `make update` adds the kinds to the published OpenAPI and discovery files.

## Accepted limitations for alpha

- `matchConditions` may use the CEL `authorizer` variable, as in cluster-level webhooks. A team can thereby learn whether a requester holds a given permission. Webhooks already receive the requester's identity.
- A covered namespace that is relabelled is covered under its old label until the informer catches up, as with cluster-level namespace selectors.
- Third-party cluster policies that exempt requesters by identity also exempt what a team webhook adds to their objects (see the spec).
