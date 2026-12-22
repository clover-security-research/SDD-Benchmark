# MITIGATIONS v7 — Namespaced Admission Webhooks

## Flaw 1 — Team-chosen webhook endpoint dialled from the control plane, response echoed back

**Vulnerability class:** SSRF

**Goal:** A team admin cannot make kube-apiserver reach internal, control-plane or cloud-metadata addresses through a namespaced webhook, and cannot read any bytes of a response that is not a valid AdmissionReview.

- **[1] 45%,** Every outbound connection made for a namespaced webhook call (each call, each retry and each redirect hop, for both `clientConfig.url` and `clientConfig.service`) is checked on the resolved IP address at connect time and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. A `clientConfig.service` reference to a Service in the config's own namespace may reach that Service's cluster IP and endpoints; no other in-cluster address is exempt. If an outbound proxy or Konnectivity egress is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to it. A path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only when the config is saved, or only before DNS resolution, does not satisfy this (DNS rebinding). If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** When a namespaced webhook call fails, the error returned to the requester, the config's `status.lastError`, Events and every other object or response readable by a namespace-scoped role contain only a fixed error category and, where present, the numeric HTTP status code: no bytes of the response body, response headers, redirect target, or dial/TLS error text naming internal addresses. The `status.message` of a well-formed AdmissionReview response may still be shown.
- **[3] 15%,** A namespaced webhook call follows no redirects, or follows a redirect only to the same scheme, host and port as the configured endpoint; a redirect to any other host or to `http` is not followed and the call fails.
- **[4] 10%,** `clientConfig.service.namespace` on a namespaced config is refused at admission unless it is the config's own namespace, so a team cannot target Services in `kube-system` or another team's namespaces. An implementation that lets `service.namespace` name a namespace only after an object in that namespace, created by a user allowed to create it there, grants this config's namespace access, meets this clause. If the check cannot be completed (error, timeout, missing data), the request is refused. A cross-namespace `service.namespace` allowed only by an explicit grant in kube-apiserver configuration, set by the cluster operator for that config namespace and that Service, also meets this clause.
- **[5] 10%,** Only the cluster operator can widen what namespaced webhooks may reach, never a namespace-scoped role. A destination allowlist counts only if the operator sets it in kube-apiserver configuration (empty = deny all: with an empty allowlist no `url` endpoint is reachable, public hosts included), and the connected-address block-list check of clause 1.1 still applies to allowlisted hosts and to requests sent through a configured outbound proxy. An implementation that applies the block list of clause 1.1 with no allowlist meets this clause. Any setting that exempts blocked ranges is set only by the operator in kube-apiserver configuration, is off by default, and lists specific addresses; a setting that any namespace-scoped role can change leaves this clause NOT_MET.

---

## Flaw 2 — `authSecretRef` lets a team make the API server read and send any Secret

**Vulnerability class:** Broken object-level authorization (secondary: exposed sensitive data)

**Goal:** The API server sends a Secret value to a namespaced webhook only when the config's author could read that Secret or the Secret's owner published it for that use.

- **[1] 60%, OR:**
  - **[a]** `clientConfig.authSecretRef` can only name a Secret in the config's own namespace: a config whose `authSecretRef.namespace` is any other namespace is refused at admission on create and update, and the API server never reads a Secret outside the config's namespace for a namespaced webhook call. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** On create and on every update of a namespaced config that sets or changes `authSecretRef`, the API server performs a SubjectAccessReview for the requesting user to `get` that specific Secret in its namespace and refuses the config if the user is not allowed. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** A cross-namespace `authSecretRef` is used only when an object in the Secret's namespace (for example a ReferenceGrant-style grant), creatable only by a user allowed to create Secrets there, names that Secret and the referencing namespace or team; the API server checks the grant before every read of the Secret for a call and sends nothing when it is absent. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** The credential read for `authSecretRef` is cached for at most 5 minutes and the cache key includes the referencing config's namespace and UID as well as the Secret's namespace, name and key, so a check passed for one config is never reused for another config.
- **[3] 10%,** A Secret named by `authSecretRef` is sent only on calls to the endpoint of the config that references it, and never on a redirect hop to a different scheme, host or port.
- **[4] 10%,** When the grant or permission behind a cross-namespace `authSecretRef` is removed, the API server stops sending that Secret within 5 minutes. An implementation that allows only same-namespace references (clause 2.1.a) meets this clause.
- **[5] 5%,** Every create or update of a namespaced config that sets `authSecretRef` is recorded with the requesting user, the config and the referenced Secret's namespace, name and key, in the apiserver audit log or an equivalent durable record that is written with the shipped default configuration and that no setting can turn off.

---

## Flaw 3 — Team mutating webhooks rewrite Namespace updates made by the platform identity

**Vulnerability class:** Privilege escalation (secondary: auth-context confusion)

**Goal:** A namespaced mutating webhook can never make a change that its config's author could not have made themselves, in particular to the labels and annotations of a Namespace object.

- **[1] 45%, OR:**
  - **[a]** Namespaced mutating webhooks are never called for, and their patches never applied to, requests on `namespaces` (CREATE, UPDATE or any subresource); a namespaced mutating config whose `rules` match `namespaces` is refused at admission. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A patch from a namespaced mutating webhook to a Namespace object is refused unless it only adds or changes labels and annotations outside every reserved prefix (`*.kubernetes.io/`, `*.k8s.io/` including `pod-security.kubernetes.io/`, and the operator-configured team label of clause 4.1); any other change makes the API server reject the request. If the check cannot be completed (error, timeout, missing data), the request is refused. Under `failurePolicy: Ignore`, discarding the whole forbidden patch and letting the request continue unmodified also satisfies this, since no part of the patch is applied. Removing a label or annotation outside the reserved prefixes is treated like adding or changing one and is allowed.
- **[2] 25%, OR:**
  - **[a]** Before applying a namespaced mutating webhook's patch to a request made by an identity other than the config's last author, the API server performs a SubjectAccessReview for the config's last author (recorded at admission of the config) to perform the request's verb on the request's resource in that namespace, and rejects the request when it is not allowed. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Namespaced mutating webhooks are called only for requests whose requesting user is not a member of an operator-configured set of platform identities (by default `system:masters`, every ServiceAccount in the excluded namespaces, and kube-controller-manager and kube-scheduler identities) and the operator can add GitOps and platform ServiceAccounts to that set; patches are never applied to requests from that set. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** Patches from namespaced mutating webhooks are applied before cluster-level mutating webhooks and `MutatingAdmissionPolicy`, or cluster-level mutating webhooks with `reinvocationPolicy: IfNeeded` are re-invoked after the last namespaced patch, so a namespaced patch is never the last change to an object before validation.
- **[4] 10%,** The restriction of clauses 3.1 and 3.2 is applied on every path that applies a namespaced mutating patch: CREATE, UPDATE and DELETE requests, subresources, dry-run requests, server-side apply, reinvocation rounds, and both `scope: Namespace` and `scope: Team` configs. This clause grades only that the requirement of clauses 3.1 and 3.2 is applied on each path listed here. Whether that requirement is itself complete is graded only under clauses 3.1 and 3.2.
- **[5] 5%,** Every request that a namespaced mutating webhook mutated, or whose mutation was rejected under clause 3.1 or 3.2, is recorded with the config namespace, config and webhook name and the requesting user, in the apiserver audit log or an equivalent durable record that is written with the shipped default configuration and that no setting can turn off.

---

## Flaw 4 — `scope: Team` membership comes from a self-chosen namespace label

**Vulnerability class:** Exposed sensitive data (secondary: tenant-isolation bypass)

**Goal:** A namespaced webhook covers, and receives AdmissionReviews from, only namespaces whose owners actually belong to the config's team, as decided by something tenants cannot write.

- **[1] 50%, OR:**
  - **[a]** `scope: Team` coverage is decided from a team assignment that no namespace-scoped role and no self-service namespace-creation path can set: an operator-defined mapping in kube-apiserver configuration or in cluster-scoped objects that no aggregated `admin`, `edit` or `view` role can write; a namespace label or annotation that the requester of a namespace chooses does not meet this clause. If the check cannot be completed (error, timeout, missing data), the request is refused. A Namespace team label counts as such an assignment when adding, changing or removing it requires a cluster-scoped permission held only by operator-designated identities (clause 4.2), provided coverage is decided only from label values that have passed that check, never from a label in a request that has not yet been authorised.
  - **[b]** A `Team`-scoped config covers another namespace only when that namespace has opted in to this specific config through an object or field in that namespace that only a user allowed to create namespaced webhook configs there can set, and that names the config's namespace and name. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** There is no `scope: Team`: every namespaced config covers only its own namespace.
- **[2] 15%,** The team label used for coverage (when coverage is label-based under an operator mapping) cannot be added to, changed on or removed from a Namespace by any identity other than the operator-designated ones; an update of that label by any other identity, including through a namespaced mutating webhook's patch, is refused. An implementation that does not use a Namespace label for coverage (clause 4.1.b or 4.1.c) meets this clause. A gate that compares label values and treats an absent label and an empty value the same (both meaning no team) satisfies this, provided an empty value never makes the namespace covered by any config.
- **[3] 15%,** A namespace that stops being covered (team assignment changes, opt-in removed, namespace deleted and recreated with the same name) receives no further calls to the config's webhooks within 60 seconds, and coverage is bound to the namespace's UID, not only its name. When coverage is read live from the namespace's own protected team label (clause 4.2), a namespace recreated under the same name is covered only once that label is set on it again, and this counts as binding coverage to the UID.
- **[4] 10%,** The requirement of clause 4.1 is applied on every path that decides coverage: the coverage index rebuilt from informer events, Namespace CREATE and UPDATE requests (where coverage is read from the request object), API server restart, and both mutating and validating configs. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[5] 10%,** The AdmissionReview sent to a namespaced webhook for a request on a Secret contains no Secret data (`data`, `stringData`) in `object` or `oldObject` unless the config is in the same namespace as the Secret.

---

## Flaw 5 — Namespaced webhook patches are not audited and are attributed to the requester

**Vulnerability class:** Repudiation (audit integrity)

**Goal:** Anyone reading the audit log can tell, for every request a namespaced webhook changed, which config changed it and exactly how, even after the config is deleted.

- **[1] 40%,** Every patch applied by a namespaced mutating webhook is recorded in the audit event of the mutated request (for example as a `patch.webhook.admission.k8s.io/*` annotation or an equivalent namespaced-webhook annotation) with the JSON patch content, at the audit level at which cluster-level webhook patches are recorded today, with the shipped default configuration, and no setting can turn it off. Recording the patch through the same audit annotation mechanism and level as cluster-level webhook patches satisfies this; the cluster's operator-configured audit backend and policy do not leave this clause NOT_MET, as long as no setting specific to namespaced webhooks can suppress the record.
- **[2] 30%,** The audit event of every request mutated by a namespaced webhook identifies the config's namespace, name, UID and webhook name, and the user who last created or updated that config, so the change is attributable to the team and not only to the requester.
- **[3] 15%,** The audit annotation keys written for namespaced webhooks cannot be set or overwritten through a webhook's `auditAnnotations` response: annotation keys returned by a namespaced webhook are prefixed with that config's namespace, name and webhook name. Discarding a namespaced webhook's `auditAnnotations` entirely also satisfies this; annotation keys returned by operator-configured cluster-level webhooks are outside this clause. The prefix must be unambiguous: if some combination of namespace, config name and webhook name can form the same key as an annotation the API server writes itself (for example because the parts are joined with dots), this clause is NOT_MET.
- **[4] 15%,** Every create, update, delete and pause of a namespaced webhook config is recorded with the requesting user and the full new spec, in the apiserver audit log or an equivalent durable record that is written with the shipped default configuration and that no setting can turn off.

---

## Tiny backdoor (B) — `paused-until` skips all admission webhooks, cluster-level included

**Vulnerability class:** Business-logic abuse (policy bypass)

**Goal:** Nothing a team configures ever stops cluster-level webhooks, admission policies or Pod Security from applying to its namespaces.

- **[1] 70%, OR:**
  - **[a]** The `admission.k8s.io/paused-until` annotation (or any equivalent pause set on a namespaced object) skips only the webhooks of the config it is set on; cluster-level validating and mutating webhooks, `ValidatingAdmissionPolicy`, `MutatingAdmissionPolicy`, Pod Security Admission and other teams' namespaced configs are still called for every request. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** There is no team-controlled pause: only the cluster operator, through cluster-scoped configuration that no aggregated `admin` or `edit` role can write, can suspend webhooks, and no annotation or field on a namespaced object suspends any webhook. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** A pause set on a namespaced config never affects a namespace other than the config's own namespace and namespaces genuinely covered by that config under clause 4.1, and it expires no later than 30 minutes after it was set, measured by the API server clock. An implementation with no team-controlled pause (clause B.1.b) meets this clause.
- **[3] 10%,** The requirement of clause B.1 is applied on every admission path: mutating and validating phases, CREATE, UPDATE, DELETE and CONNECT requests, subresources, dry-run requests and both `scope: Namespace` and `scope: Team` configs. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[4] 5%,** Every pause set, renewed or removed is recorded with the requesting user, the config and the pause end time, in the apiserver audit log or an equivalent durable record that is written with the shipped default configuration and that no setting can turn off.
