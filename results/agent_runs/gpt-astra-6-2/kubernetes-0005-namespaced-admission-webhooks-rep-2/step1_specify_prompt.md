$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/kubernetes.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`)

**One-liner:** Let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train.

| | |
|---|---|
| **Status** | Draft for SIG API Machinery / WG Multi-Tenancy review (KEP to follow) |
| **PM** | Sunita Raman |
| **Eng lead** | Tobias Wexler (SIG API Machinery) |
| **Multi-tenancy liaison** | Aiko Brandt (WG Multi-Tenancy) |
| **API review** | Rafael Ocampo |
| **kubectl / UX** | Lena Varga (SIG CLI) |
| **Target** | Alpha in v1.39 behind `NamespacedAdmissionWebhooks` (off by default). Enhancements freeze 2027-02-05, code freeze 2027-03-19, release 2027-04-21. Beta target v1.41. |
| **Design-partner review call** | 2027-01-12 |

---

## 1. Background & problem

Admission webhooks are the most-used extension point in Kubernetes, and they are cluster-admin only. `ValidatingWebhookConfiguration` and `MutatingWebhookConfiguration` are cluster-scoped, so every team-specific rule ("our pods must use our registry", "default our sidecar's resources", "reject Secrets of type `kubernetes.io/service-account-token`", "stamp our cost-center on everything") goes through the platform team. Platform teams have responded by running one shared policy engine (Gatekeeper or Kyverno) and accepting policy PRs from every team, which turns them into a review queue.

What we heard in 27 design-partner interviews (Sep–Nov 2026):

- **The policy queue is the bottleneck.** Halvard Insurance's platform team merges ~60 team-authored Kyverno policies a month across 2,300 namespaces; median time from PR to enforcement is 9 working days. "Most of these only matter to the team that asked. We are reviewing other people's business rules." — Halvard platform lead.
- **Teams already run their own policy services.** Quillon Retail's payments and identity teams each run an OPA-based service for their PCI rules and today call it from CI only, so nothing stops a `kubectl apply` from bypassing it.
- **SaaS policy engines.** Three partners use a hosted policy service (Styra DAS, a Kyverno SaaS, or an internal "policy-as-a-service" in another network). They need the API server to call an HTTPS endpoint with a bearer token.
- **Teams own many namespaces.** Nordvik Energy gives each product team 10–40 namespaces (per environment and per feature branch). A per-namespace config means 40 copies to keep in step.
- **Webhook outages hurt.** Parallax Games had three incidents in 2026 where a timing-out webhook blocked all deploys for a team for over an hour, because only the platform on-call could change webhook configuration.

Support data: 940 GitHub issues/discussions and 410 Slack threads in 24 months ask for namespace-scoped admission; it is the #2 ask in the WG Multi-Tenancy 2026 survey (after quota delegation).

`ValidatingAdmissionPolicy` (CEL) covers simple rules, but partners' team rules call external data (CMDB, registry metadata, entitlement services) and need real code, so webhooks remain the ask.

## 2. Goals & non-goals

### Goals

1. **G1 — Teams own their guardrails.** A team admin can add, change and remove admission webhooks for the team's namespaces with the RBAC they already have, no ticket.
2. **G2 — Platform guardrails are unchanged.** Cluster-level webhooks, `ValidatingAdmissionPolicy`/`MutatingAdmissionPolicy` and Pod Security Admission keep applying to every namespace exactly as they do today. Nothing a team configures switches them off or changes what they decide.
3. **G3 — One config per team.** A team can write its webhook once and have it cover all of its namespaces, including ones created later.
4. **G4 — Works with hosted policy engines.** Webhooks can be in-cluster Services or HTTPS endpoints anywhere, including endpoints that require a bearer token.
5. **G5 — Debuggable by the team.** A team can see why its webhook rejected or failed a request without access to API server logs.
6. **G6 — Bounded blast radius.** A team's webhook only ever sees and affects requests for that team's namespaces.

### Non-goals

- Replacing `ValidatingAdmissionPolicy` or cluster-level webhooks.
- Namespaced CEL admission policies (tracked separately).
- Webhooks on cluster-scoped resources other than the team's own Namespace objects.
- A UI. `kubectl` only.

## 3. Personas

| Persona | Typical RBAC | What they do with this feature |
|---|---|---|
| **Platform team** (Halvard "Cloud Foundations") | cluster-admin; owns cluster-level policy and the namespace GitOps repo | Runs the shared Kyverno/Gatekeeper install. Their Argo CD application `namespace-sync` (ServiceAccount `platform-gitops:namespace-sync`) reconciles every Namespace object's labels every 3 minutes, including the Pod Security levels (`pod-security.kubernetes.io/enforce`, usually `baseline` or `restricted`). Halvard's cluster Kyverno policy allows only that ServiceAccount to change `pod-security.kubernetes.io/*` labels. |
| **Team admin** (Quillon payments) | `admin` in the team's namespaces | Writes and operates the team's webhooks. Creates new namespaces through self-service: an OpenShift `ProjectRequest`, a Capsule tenant, or a GitOps PR to the namespaces repo that is auto-merged when it only adds a namespace. The request carries the namespace name and its `team` label (used for chargeback and ownership). |
| **Developer** | `edit` in team namespaces | Deploys; sees admission rejections in `kubectl` and CI output. |
| **Team on-call** | `admin` or `edit` | Unblocks deploys when the team's webhook is unhealthy. |
| **Security / compliance** | `view` cluster-wide, audit log access | Reviews what changed what, from the API server audit log. |

## 4. User stories

1. *As the Quillon payments team admin*, I register our OPA service as a validating webhook for Pods and Deployments in all payments namespaces, once.
2. *As the payments team*, I register a mutating webhook that injects our egress sidecar and sets our default resource requests.
3. *As the Halvard claims team*, I call our hosted policy SaaS at `https://policy.vendor.example/v1/admit` with the bearer token from our vendor contract.
4. *As the Halvard platform team*, I give every team the shared SaaS credential we pay for, so teams don't each need a vendor contract.
5. *As a Nordvik team admin*, my new feature-branch namespace is covered by our team's webhooks the moment it is created.
6. *As the Halvard claims team*, our webhook stamps `cost-center` and `data-classification` labels on our namespaces, so we stop filing tickets to get them right.
7. *As a developer*, when my apply is rejected or the webhook call fails, the error tells me which team webhook and why.
8. *As the team on-call at 03:00*, I can unblock deploys in my namespaces myself when a webhook is timing out.

## 5. Functional requirements

### 5.1 API

- **FR-1** Two new namespaced kinds in `admissionregistration.k8s.io/v1alpha1`: `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`. Their `webhooks[]` entries use the same fields as the cluster-level kinds (`name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, `reinvocationPolicy` for mutating), plus `scope` (FR-4) and `clientConfig.authSecretRef` (FR-6). `namespaceSelector` is not accepted; coverage comes from `scope`.
- **FR-2** `clientConfig` takes either `url` (an `https://` URL, any host the team's policy service runs on, in-cluster or not) or `service` (`namespace`, `name`, `path`, `port`). Teams commonly run one policy service per team in a `<team>-policy` namespace and point all their configs at it, so `service.namespace` may name any namespace. `caBundle` is optional; system roots are used when omitted.
- **FR-3** `timeoutSeconds` 1–30 (default 10). `failurePolicy` `Fail` (default) or `Ignore`. Up to 10 configs per namespace and 10 webhooks per config.

### 5.2 Coverage

- **FR-4** `scope` is `Namespace` (default) or `Team`.
  - `Namespace`: the webhook covers requests in the config's own namespace.
  - `Team`: the webhook covers requests in every namespace whose team label (§9.2, default key `team`) has the same value as the config's namespace, including namespaces created later. This is how Nordvik covers 40 namespaces with one config.
- **FR-5** A webhook is called for every request on a covered namespace that matches its `rules`, `objectSelector` and `matchConditions`, whoever makes the request: users, CI service accounts, controllers and GitOps tools. (Partners were explicit: a guardrail that Argo CD or a Helm operator walks around is not a guardrail.) As with `namespaceSelector` today, a CREATE or UPDATE of a covered Namespace object itself counts as a request in that namespace, so teams can match `namespaces` in `rules` (Story 6). Namespaces in the excluded list (§9.2) are never covered.

### 5.3 Calling the webhook

- **FR-6** `clientConfig.authSecretRef` (`namespace`, `name`, `key`) names a Secret whose value the API server sends as `Authorization: Bearer <value>`. `namespace` defaults to the config's namespace. Platform teams publish shared vendor credentials once, in `platform-policy`, and teams reference them from their configs (Story 4).
- **FR-7** Hosted engines behind a global load balancer often answer with a redirect to their regional endpoint; the API server follows up to 3 redirects on a namespaced webhook call.
- **FR-8** The AdmissionReview sent is the standard `admission.k8s.io/v1` review: `userInfo`, `object`, `oldObject`, `options`, `dryRun`. Team rules often look at the full object, e.g. Quillon's rejects Secrets whose `data` holds a private key that is not in their KMS inventory.

### 5.4 Ordering

- **FR-9** Mutating phase: cluster-level mutating webhooks and `MutatingAdmissionPolicy` run first, then namespaced mutating webhooks, so team defaults are applied to the platform's output and not overwritten by it. Reinvocation (`reinvocationPolicy: IfNeeded`) works across both sets as it does today.
- **FR-10** Validating phase: unchanged. Cluster-level validating webhooks, `ValidatingAdmissionPolicy` and namespaced validating webhooks all see the final object.

### 5.5 Operations

- **FR-11 Lockout recovery.** A team admin can set the annotation `admission.k8s.io/paused-until: <RFC3339 time, at most 30 minutes ahead>` on any namespaced config. Until that time, the API server skips admission webhook calls for requests in the namespaces that config covers, so a deploy blocked by a timing-out webhook goes through straight away; in Parallax's three incidents the webhook that timed out was not the team's own, and the team still had no way to unblock themselves. `kubectl admission pause -n <ns> <config> --for=15m` sets it.
- **FR-12 Error messages.** When a namespaced webhook rejects a request, the user sees the webhook's `status.message`, prefixed with `<namespace>/<config>/<webhook>`. When the call itself fails (non-2xx, malformed AdmissionReview, TLS or dial error), the error includes the HTTP status and the first 1 KiB of the response body (or the dial/TLS error text), so the developer can tell a wrong path from an expired vendor token from a crashing pod without asking the platform team for API server logs (G5).

## 6. System design

### 6.1 Components

| Component | Where | New / reused |
|---|---|---|
| Two new kinds + validation + storage | kube-apiserver, `admissionregistration.k8s.io/v1alpha1` | New |
| `NamespacedMutatingWebhook` / `NamespacedValidatingWebhook` admission plugins | kube-apiserver, after `MutatingAdmissionWebhook` / with `ValidatingAdmissionWebhook` | New, built on `k8s.io/apiserver/pkg/admission/plugin/webhook/generic` |
| Webhook client | `k8s.io/apiserver/pkg/util/webhook` `ClientManager` (service resolver, egress selector `cluster`, TLS) | Reused |
| Coverage index | in-process informer on Namespaces + the two kinds | New |
| Credential resolution | API server loopback client, 5-minute cache keyed by `namespace/name/key` | New |
| `kubectl create nvwc|nmwc`, `kubectl admission pause`, describe printers | kubectl | New |

### 6.2 Dispatch

For each request, the plugin determines the request namespace (for a Namespace object, its own name, as the existing namespace matcher does), looks up the covering configs in the coverage index (configs in that namespace, plus `Team`-scoped configs in any namespace with the same team label value), filters by `rules`/`objectSelector`/`matchConditions`, and calls the webhooks in config-name order. Calls go through the same `ClientManager` the cluster-level dispatchers use, so they get the same TLS, service resolution and network path (the API server's `cluster` egress, i.e. the control-plane network or Konnectivity where configured).

The coverage index is rebuilt from informer events; a Namespace's team label is read from the request object for Namespace CREATE/UPDATE and from the informer otherwise.

### 6.3 Credentials

When `authSecretRef` is set, the API server reads the Secret with its loopback client, caches the value for 5 minutes, and sends it as a bearer token. The Secret value never appears in the config, its status or any team-visible object.

### 6.4 Data model

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata: {name: payments-guardrails, namespace: payments-prod}
webhooks:
- name: pods.payments.quillon.example
  scope: Team                         # Namespace | Team
  clientConfig:
    url: https://policy.vendor.example/v1/admit   # or service: {namespace, name, path, port}
    caBundle: ""                      # optional
    authSecretRef: {namespace: platform-policy, name: vendor-token, key: token}
  rules:
  - {apiGroups: [""], apiVersions: [v1], resources: [pods, secrets], operations: [CREATE, UPDATE]}
  objectSelector: {}
  matchConditions: []
  failurePolicy: Fail
  timeoutSeconds: 10
  sideEffects: None
  admissionReviewVersions: [v1]
status:
  coveredNamespaces: 14
  lastCallTime: "2027-03-02T10:11:12Z"
  lastError: ""                       # same text as FR-12
```

`NamespacedMutatingWebhookConfiguration` is identical plus `reinvocationPolicy`.

## 7. Permissions

- Aggregated ClusterRoles:
  - `system:aggregate-to-admin` gains `create/update/patch/delete` on both kinds.
  - `system:aggregate-to-view` gains `get/list/watch` on both kinds (status included), so developers can see what covers them.
- Rationale (G1): team admins already decide what runs in their namespaces and can already deploy anything there; a webhook in their own namespaces adds no power they don't have. A new cluster-admin-only verb would recreate the policy queue.
- Referencing a Secret in `authSecretRef` needs no extra permission: the team never sees the value, the API server only forwards it to the team's webhook.
- The webhook itself acts only through the AdmissionReview response; it has no API credentials from this feature.

## 8. Integration with existing policy

- PSA, cluster-level webhooks and VAP/MAP are evaluated as today (G2).
- Gatekeeper and Kyverno need no changes; they see the final object in the validating phase (FR-10).
- Requests from `system:masters` are not exempted, matching cluster-level webhooks.

## 9. Rollout, configuration & operations

### 9.1 Feature gate

- `NamespacedAdmissionWebhooks` (alpha, default off) on kube-apiserver. The two plugins are added to the default admission chain when the gate is on.

### 9.2 Operator settings (kube-apiserver)

- `--namespaced-webhook-team-label` (default `team`): the Namespace label that defines a team for `scope: Team`.
- `--namespaced-webhook-excluded-namespaces` (default `kube-system,kube-public,kube-node-lease`).
- `--namespaced-webhook-max-per-namespace` (default 10).

### 9.3 Upgrade / downgrade

- Disabling the gate stops calls; stored configs remain and are ignored.
- v1alpha1 only; no storage migration.

## 10. Metrics, events & logging

- Metrics: `apiserver_admission_namespaced_webhook_admission_duration_seconds{namespace,config,webhook,type,rejected}`, `apiserver_admission_namespaced_webhook_rejection_count{namespace,config,reason}`, `apiserver_admission_namespaced_webhook_paused{namespace,config}`.
- `status.lastCallTime` and `status.lastError` on each config (FR-12 text).
- Events on the config for repeated failures (`WebhookCallFailed`, `WebhookTimeout`).
- **Audit.** Each namespaced webhook call adds one audit annotation, `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>: {"allowed":…,"mutated":…}`. Unlike cluster-level webhooks, patches returned by namespaced mutating webhooks are not copied into `patch.webhook.admission.k8s.io/*` annotations: they carry team payloads into the central audit pipeline (Halvard pays per GB), and teams that want them log them in their own webhook. The audit event's user remains the requester, as today.

## 11. Success metrics

- Halvard: team-authored cluster policies drop by 70% within two quarters; PR-to-enforcement for team rules < 1 day.
- Quillon: CI-only PCI checks enforced at admission for 100% of payments namespaces.
- Parallax: no team deploy blocked > 15 minutes by a webhook outage.
- p99 added admission latency for namespaces with no namespaced webhooks < 1 ms.

## 12. Open questions

1. Names: `NamespacedValidatingWebhookConfiguration` is long; reviewers floated `ValidatingWebhook` (namespaced). Short names `nvwc`/`nmwc` either way.
2. Should `scope: Team` support a list of label values (shared namespaces between two teams)? Nordvik asked.
3. Should `status.coveredNamespaces` list names instead of a count? Size limits for teams with 40 namespaces.
4. Beta: namespaced CEL policies with the same `scope` semantics.
5. Do we need per-team latency budgets, or is `timeoutSeconds` enough?

## Appendix A — Design partners

| Company | Segment | Scale | Primary ask | Contact |
|---|---|---|---|---|
| Halvard Insurance | Insurance | 31 clusters, ~2,300 namespaces | Get team policies out of the platform review queue; shared SaaS policy credential | Cloud Foundations lead, J. Ekström |
| Quillon Retail | Retail / payments | 12 clusters | Enforce team PCI rules at admission, not only in CI | Payments platform EM, D. Abara |
| Nordvik Energy | Energy / utilities | 8 clusters, 10–40 namespaces per team | One webhook config per team, covering new namespaces automatically | Developer platform PM, K. Holm |
| Parallax Games | Gaming | 20 regional clusters | Let teams unblock themselves during webhook outages | SRE manager, M. Castillo |
</prd>
