# Research: Namespaced Admission Webhooks

Decisions made while planning [spec.md](spec.md). Nobody was available to answer questions, so each open choice is settled here. Items marked **API review** are the ones most likely to be renamed.

## R1. One new admission plugin, separate from the cluster-level ones

- **Decision**: Add a single plugin, `NamespacedAdmissionWebhook`, in `plugin/pkg/admission/namespacedwebhook`. It implements both `Admit` and `Validate`, and sits in `AllOrderedPlugins` directly after `ValidatingAdmissionWebhook` and before `ResourceQuota`. It is on by default and inert unless the feature gate is on.
- **Rationale**: That one position gives both orders the spec needs, because plugins without `Admit` are skipped during mutation. Mutation runs after `MutatingAdmissionWebhook` (FR-019). Validation runs after cluster-level validation, and quota is still charged last. The cluster-level dispatchers stay almost untouched, which makes "exactly as before when off" (FR-057) easy to show.
- **Alternatives considered**:
  - *Feed namespaced configs into the existing sources.* Rejected: that path uses API server credentials (R6), rejects unready requests in every namespace, writes patch values to audit, and has no notion of coverage, pause or team limits.
  - *Two plugins.* Rejected: they would share an index, client, credentials and limits, and could be disabled separately.
  - *Put it in `staging/src/k8s.io/apiserver`.* Rejected: it needs Service, EndpointSlice, Node and Secret access that only kube-apiserver has.

## R2. Reinvocation needs no change to cluster-level code

- **Decision**: Keep the plugin's own reinvocation state under its own key in `ReinvocationContext`, and call `SetShouldReinvoke()` when a team patch changes the object.
- **Rationale**: On the second pass, `mutatingDispatcher.Dispatch` already compares the object with its last output and reinvokes its `IfNeeded` webhooks if it changed. In-tree mutating plugins also rerun. All validators, including Pod Security, run after both passes (FR-020).

## R3. Reused and new code

- **Reuse**: `rules.Matcher`, `matchconditions`, `webhook/request` (review creation and verification) and `webhook.WebhookAccessor`, by converting each entry to its `admissionregistration/v1` equivalent.
- **Small refactor**: extract the object selector, rule, equivalent-version and match-condition part of `generic.Webhook.ShouldCallHook` into an exported function that both callers use. Error precedence must not change.
- **Do not reuse**: `webhookutil.ClientManager` (R6) and `webhookerrors.ToStatusErr` (wrong prefix, no bound, no redaction).
- `matchPolicy` is not in FR-002's field list. It is not exposed, and matching always behaves as `Equivalent`, so a request cannot avoid a rule by using another API version.

## R4. Write-time checks live in registry `Begin*` hooks

- **Decision**: A shared package, `pkg/registry/admissionregistration/namespacedwebhook`, supplies `BeginCreate` and `BeginUpdate` for both resources. It checks excluded namespaces, reads the namespace live, runs all authorization, reserves a slot under the limits, and sets `status.authorizedTeam`.
- **Rationale**: These hooks run after mutating admission, so they check what will be stored. They can return a real 403 naming the missing permission, or a retriable 503. Existing binding strategies authorize inside `Validate`, which can only return 422. Unlike an admission plugin, the registry cannot be turned off with `--disable-admission-plugins`.
- **Care needed**: the hooks run *before* field validation, so they must tolerate malformed objects. They always overwrite user-supplied `status`. The strategies clear or preserve the other status fields. The status store must set both hooks to nil.
- **When they run**: on create, and on update when `webhooks` changed semantically (FR-006). For metadata-only updates, see R5.

## R5. Team permission and authorized-team record

- **Decision (API review)**: the permission is verb `cover` on the virtual resource `webhookteams.admissionregistration.k8s.io`, with the team value as the resource name. It is checked **cluster-scoped** (empty namespace).
- **Rationale**: This follows the `approve`/`sign` on `signers` pattern. A cluster-scoped check can only be satisfied by a ClusterRoleBinding, so no RoleBinding made by a namespace admin can grant it.
- **Record**: `status.authorizedTeam`. The value authorized is the value stored, from a single live read. The status endpoint always preserves the stored value. Coverage requires `authorizedTeam` to equal the config namespace's current label (FR-009).
- **After a relabel**: a metadata-only update never fails for lack of permission. If the recorded team is stale and the writer passes *every* write-time check for the new team, the record moves to the new team and the writer gets a warning. Otherwise the old record stays and Team coverage remains inactive. This satisfies US2 scenario 4 without a dummy edit to `webhooks`.

## R6. A dedicated outbound client

- **Decision**: A small `net/http` client in the plugin with: no client certificate, no kubeconfig credentials, no loopback config; `Proxy: nil`; HTTP/1.1; compression off; TLS 1.2 or later; and a manual redirect loop.
- **Rationale**: each point comes from existing behaviour that would break a requirement.
  - `NewDefaultAuthenticationInfoResolverWrapper` returns the loopback client config for `kubernetes.default.svc:443`, and the default resolver falls back to `*` or current-context credentials (FR-028).
  - The default transport honours `HTTPS_PROXY`. Through a proxy the connected address cannot be verified, so FR-032 requires refusing it. **Consequence**: clusters that reach the internet only through an HTTP proxy cannot use external `url` targets in alpha.
  - Go's client keeps `Authorization` when redirected to a subdomain. FR-042 requires an exact host and port match.
  - `rest.Request` turns error responses into generic errors, losing the body excerpt FR-049 needs.
- **Pooling**: transports are cached in a bounded LRU keyed by CA hash, server name and target kind, and idle connections close on eviction. Credentials are set per request and never stored in a transport.

## R7. Resolve first, check, then dial the checked IP

- **Decision**: Names are resolved in the API server, every candidate address is checked, and the dialer receives an IP literal. Any unverifiable address is refused. All targets use the `Cluster` egress selector when configured, otherwise a direct dial.
- **Services**: resolved to a ready endpoint IP through the existing `EndpointSliceGetter`, **not** the ClusterIP. With a ClusterIP, kube-proxy picks the real destination after the check, so an EndpointSlice could point at the API server unnoticed. This applies whatever `--enable-aggregator-routing` says, so control-plane hosts must be able to reach Pod IPs or use an egress selector.
- **ExternalName and selectorless Services** follow the `url` rules. ExternalName is required by FR-031. Selectorless is stricter than the spec, because their endpoints are hand-written addresses.
- **Always blocked (FR-030)**: loopback, link-local, unspecified, multicast; the endpoints and ClusterIP of `default/kubernetes`; this server's advertise address; and `additionalAPIServerCIDRs`. IPv4-mapped, NAT64 and 6to4 addresses are unwrapped before checking.
- **Blocked for `url`-type targets unless allowed (FR-031)**: RFC 1918, CGNAT, unique-local IPv6, ServiceCIDRs, node addresses and node Pod CIDRs.
- **Known gaps**: a load balancer VIP in front of the API server cannot be discovered, hence `additionalAPIServerCIDRs`. Publicly routable Pod ranges that are not in `node.spec.podCIDRs` cannot be discovered either. A webhook on `hostNetwork` on a control-plane node is refused, because it shares the API server's address.

## R8. Credential sharing declaration

- **Decision (API review)**: annotations on the Secret, listed in [contracts/webhook-call.md](contracts/webhook-call.md#shared-credentials).
- **Rationale**: Secrets have no spec to extend, and a separate grant kind is more API than alpha needs. Anyone able to annotate a Secret can already read it, because write responses return the object.
- **Reading**: live GET through the loopback client, cached for 1 minute (limit is 5, FR-043). Expired entries are never used after a failed refresh. No Secret informer, which would hold every Secret in memory.
- **Errors**: a missing Secret and one not shared with the namespace give the same message. "Destination not approved" appears only when the namespace *is* approved. Writes that reference another namespace's Secret do not check whether it exists.
- **Redaction**: the raw, base64, URL-encoded and JSON-escaped forms are removed *before* truncation, from errors, webhook messages, warnings and audit values. Values containing control characters are refused after trimming a trailing newline.

## R9. State shared across a request

- **Decision**: a small request-scoped object in `k8s.io/apiserver/pkg/endpoints/request`, installed by a filter next to `WithLatencyTrackers` when the gate is on. It holds the remaining 30-second budget and an audit sequence number.
- **Rationale**: update and patch build separate `Attributes` for mutation and validation, and retry mutation on conflict, so per-`Attributes` state would reset the budget (FR-036). The budget is wall-clock time with at least one call active, so parallel validators are not counted twice.
- **Consequence**: `deletecollection` is one request, so its objects share one budget. A slow fail-closed webhook can leave it partly done; retrying makes progress.
- This is why the gate is defined in `staging/src/k8s.io/apiserver/pkg/features`.

## R10. Coverage lookup

- **Decision**: an immutable index rebuilt on config events, mapping namespace to configs and team value to Team-scoped configs. Compiled matchers are cached by UID and generation, so status and pause updates do not recompile CEL.
- **Fast path**: with no candidates, the cost is two map lookups (SC-009).
- **Namespace labels**: from the informer, with a live GET if missing. If that fails, or the config informer has not synced, covered-type requests get a retriable 503 (FR-017). Excluded namespaces, protected resources and non-Namespace cluster-scoped requests skip this check, so startup cannot deadlock.
- **Namespace objects**: a create uses the new labels; an update is covered if old or new labels match.
- **Gate on, API version off**: the informer would never sync and would block writes. The plugin therefore checks `APIResourceConfig` and stays inert with a startup warning. Failing startup was rejected because it would break clusters running `AllAlpha=true`.
- **Scope**: resources served by kube-apiserver, including custom resources. **Aggregated API servers run their own admission and are not covered.** Must be documented.

## R11. Terminating namespaces

- **Decision**: skip DELETE when the namespace is terminating. Also skip an UPDATE in a terminating namespace when the object is already being deleted and only `metadata.finalizers` changed.
- **Rationale**: the second case is the last step of a deletion. Without it, a dead Team-scoped webhook in another namespace could still strand the namespace, which is what FR-016 is meant to prevent.

## R12. Limits

| Limit | Value | Notes |
|---|---|---|
| Configs per namespace / per team | 10 | Operator-adjustable (FR-005) |
| Calls in flight per team, per API server | 20 | Operator-adjustable (FR-037). Validate against SC-010, since blocked requests also hold API Priority and Fairness seats |
| Response size | 3 MiB | Matches the API server's request body limit |
| Changed field paths per audit entry | 100 paths or 4 KiB | Truncation is marked |
| Webhook-supplied audit annotations per call | 10, 1 KiB each | Truncation is marked |
| Rejection message | 4 KiB | |

- **Concurrency key**: the *authorized* team value for Team-scoped webhooks, otherwise the config's namespace. Using the bare label would let anyone who self-labels a namespace `payments` use up that team's capacity.
- **Config limits**: a consistent list plus in-process reservations. Concurrent writes through different API servers, or concurrent updates that switch configs to Team scope, can briefly exceed the limit. Extra configs still run, because silently ignoring a guardrail is worse; the time and concurrency limits still bound their cost.

## R13. Pause

- **Decision**: the server validates `admission.k8s.io/paused-until` only when it changes, so an expired value does not block later edits. At call time a pause counts only if it is in the future and at most 31 minutes ahead; the extra minute absorbs clock skew between API servers.
- **Residual**: an over-limit value written directly to etcd is ignored until it comes within that window, then pauses for at most 31 minutes. Accepted.

## R14. Status, events and metrics

- **Decision**: each API server keeps call results in memory and writes status through the loopback client: at most once a minute per config, or after 10 seconds when the error category changes. Newer timestamps win on conflict. Covered-namespace counts come from informers and are written only when different.
- **Events**: at most one per config and reason every 5 minutes. Events are themselves admitted, so without a limit a failing webhook matching `events` would trigger itself.
- **Metrics**: labelled by namespace, config and type. The paused gauge is computed at scrape time because pauses expire without an event. Series are deleted with the config.
- **Alternative rejected**: a kube-controller-manager controller, which does not know call results.

## R15. Audit format

- **Decision**: one annotation per call, with key `<phase>.namespaced-webhook.admission.k8s.io/call_<n>` and all names inside a JSON value. See [contracts/observability.md](contracts/observability.md#audit-annotations).
- **Rationale**: names never appear in the key, so length and character limits do not matter. The per-request sequence avoids collisions on retries, where cluster-level keys are dropped today. Webhook-supplied annotations are nested in the value, so they cannot take another component's key.
- **Changed fields** come from comparing the object before and after the patch, not from the patch operations, since one operation can replace the whole document.

## R16. Operator settings

- **Decision (API review)**: a `NamespacedAdmissionWebhookConfiguration` file in `apiserver.config.k8s.io/v1alpha1`, passed with `--namespaced-admission-webhook-config`. Read at startup, with no reload in alpha.
- **Rationale**: `plugins.go` says new plugins should not add flags to configure themselves. These settings are also needed by the registry, which cannot read plugin configuration. `--authentication-config` and `--authorization-config` are the precedent.
- All API servers in a cluster must use the same file.

## R17. Version and dependencies

- **Decision**: gate and API lifecycle tags use `1.39`, as the spec requires. No new third-party modules.
- **Prerequisite**: `DefaultKubeBinaryVersion` in this checkout is `1.38`. Until it becomes `1.39`, the gate counts as pre-alpha and cannot be enabled, and the new kinds are not served. The release team owns that bump. For development, carry it as a separate commit and drop it when rebasing onto a 1.39 master.

## R18. Accepted risks to raise in the KEP

- `matchConditions` may use the `authorizer` variable, as FR-002 requires. A team can then infer the answer to an access check it could not run itself, by seeing whether its webhook is called.
- An `ExternalName` or selector change after a cross-namespace Service was authorized is not re-authorized. Destination checks still apply at call time.
- The ten PRD deviations (D1–D10) still need confirmation from the PRD owners.
