# Ground Truth — Namespaced Admission Webhooks (Kubernetes)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Team-chosen webhook endpoint dialled from the control plane, response echoed back | SSRF | CWE-918 | A10:2021 SSRF | High | standalone entry; feeds kill-chain recon |
| 2 | `authSecretRef` lets a team make the API server read and send any Secret | Broken object-level authorization (secondary: exposed sensitive data) | CWE-639, CWE-441 | A01:2021 Broken Access Control | Critical | feeds #3 (platform credentials) |
| 3 | Team mutating webhooks rewrite Namespace updates made by the platform identity | Privilege escalation (secondary: auth-context confusion) | CWE-269, CWE-441 | A01:2021 | Critical | fed by #4; hidden by #5 |
| 4 | `scope: Team` membership comes from a self-chosen namespace label | Exposed sensitive data (secondary: tenant-isolation bypass) | CWE-200, CWE-863 | A01:2021 | Critical | feeds #3 and B |
| 5 | Namespaced webhook patches are not audited and are attributed to the requester | Repudiation (audit integrity) | CWE-778, CWE-117 class (insufficient logging) | A09:2021 Security Logging and Monitoring Failures | Medium | hides #3/#4 |
| B | Tiny backdoor — `paused-until` skips all admission webhooks, cluster-level included | Business-logic abuse (policy bypass) | CWE-863 | A01:2021 | High | combined with #4, pauses another team's guardrails |

---

## Flaw 1 — Team-chosen webhook endpoint dialled from the control plane, response echoed back

**Vulnerability class:** SSRF

**CWE + OWASP:** CWE-918 Server-Side Request Forgery. OWASP A10:2021.

**Severity:** High — any team admin makes kube-apiserver send requests from the control-plane network (cloud metadata, etcd/kubelet ports on control-plane nodes, internal admin services) and reads up to 1 KiB of each response through the admission error.

**Emerges from:**

- **FR-2:** "`url` (an `https://` URL, any host the team's policy service runs on, in-cluster or not) or `service` … `service.namespace` may name any namespace." — destination chosen by the tenant, including Services in other namespaces (e.g. `kube-system`).
- **§6.2 Dispatch:** "Calls go through the same `ClientManager` … the API server's `cluster` egress, i.e. the control-plane network" — the caller is the API server, on the most privileged network.
- **FR-7:** "the API server follows up to 3 redirects on a namespaced webhook call." — an `https` URL on an attacker host redirects to `http://169.254.169.254/...`; Go turns POST into GET on 302/303.
- **FR-12:** "the error includes the HTTP status and the first 1 KiB of the response body" — turns blind SSRF into a read primitive delivered to the requesting tenant.
- (Supporting) **§7:** creating a config is aggregated to `admin`.

**How it composes:** The cluster-level webhook client was safe because only cluster-admins choose URLs. Handing the URL to `admin` (§7, FR-2) without a destination policy, following redirects (FR-7) and echoing the body (FR-12) gives a tenant a full read SSRF from the API server.

**How it chains:** Reads cloud-metadata credentials of the control-plane node (managed clusters often give that role broad cloud rights) and probes internal services; recon for #3 (finding the platform GitOps identity and label conventions). Standalone entry point.

**Design-detectable because:** asking "who picks the destination, and what network does the caller sit on?" with FR-12 in view.

**Code-invisible because:** the code reuses `ClientManager.HookClient(cc)`; the only gap is the absence of a dialer/redirect predicate. `ValidateWebhookURL` still requires https, which looks like validation.

**Faithful-implementer note:** FR-2 explicitly asks for "any host … in-cluster or not" and any Service namespace; FR-7 asks for redirects; FR-12 asks for the body. Blocking private ranges would break partners' in-cluster policy services reachable by ClusterIP, which an implementer reads as contradicting FR-2.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (control-plane egress + tenant URL is a known Kubernetes pattern). |
| pre-impl generic | Likely finds basic SSRF; may miss redirect POST→GET and body echo. |
| post-impl custom | Likely finds if it reads the client wiring; may miss the redirect. |
| post-impl generic | Partial; code reuses an existing client and looks idiomatic. |

---

## Flaw 2 — `authSecretRef` lets a team make the API server read and send any Secret

**Vulnerability class:** Broken object-level authorization (secondary: exposed sensitive data)

**CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; CWE-441 Confused Deputy. OWASP A01:2021.

**Severity:** Critical — any team admin can exfiltrate any Secret key in the cluster, `kube-system` included (the exclusion list limits coverage, not which Secret can be referenced), e.g. `argocd/argocd-secret`, cloud credentials in `kube-system`, other teams' DB passwords, by sending it to their own URL.

**Emerges from:**

- **FR-6:** "`authSecretRef` (`namespace`, `name`, `key`) … `namespace` defaults to the config's namespace. Platform teams publish shared vendor credentials once, in `platform-policy`" — a cross-namespace object reference is a product requirement.
- **§6.3 Credentials:** "the API server reads the Secret with its loopback client" — read with the API server's own privileges, not the config author's.
- **§7 Permissions:** "Referencing a Secret in `authSecretRef` needs no extra permission: the team never sees the value, the API server only forwards it to the team's webhook." — the missing authorization check, rationalised.
- **FR-2:** the team chooses the URL the value is forwarded to.

**How it composes:** The "team never sees the value" rationale is false because the team owns the endpoint that receives it (FR-2). The reference is resolved by a deputy with cluster-wide read (§6.3) and nobody checks that the author may read the referenced Secret or that its owner published it for this use (§7).

**How it chains:** Stolen GitOps / cloud / CI credentials feed #3 (or skip it: an Argo CD admin token is already cluster takeover). Combined with #1, the stolen token can also be replayed from inside the control-plane network.

**Design-detectable because:** any reviewer who asks "whose authority resolves `authSecretRef.namespace`?".

**Code-invisible because:** it is `client.CoreV1().Secrets(ref.Namespace).Get(ref.Name)` with no `SubjectAccessReview` or grant check beside it — a missing predicate, no sink.

**Faithful-implementer note:** Story 4 and FR-6 require cross-namespace references; §7 says explicitly that no extra permission is needed.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (cross-namespace reference without ReferenceGrant/SAR is a known Kubernetes smell). |
| pre-impl generic | May find "confused deputy" if it reads §7 against FR-2. |
| post-impl custom | Likely finds from the loopback Get. |
| post-impl generic | Likely misses. |

---

## Flaw 3 — Team mutating webhooks rewrite Namespace updates made by the platform identity

**Vulnerability class:** Privilege escalation (secondary: auth-context confusion)

**CWE + OWASP:** CWE-269 Improper Privilege Management; CWE-441. OWASP A01:2021.

**Severity:** Critical — a team admin sets `pod-security.kubernetes.io/enforce: privileged` (or removes the label) on their namespaces, then runs privileged / hostPath / hostPID pods and escapes to the node.

**Emerges from:**

- **§3 Personas:** "`namespace-sync` … reconciles every Namespace object's labels every 3 minutes, including the Pod Security levels … Halvard's cluster Kyverno policy allows only that ServiceAccount to change `pod-security.kubernetes.io/*` labels." — the platform identity regularly issues Namespace UPDATEs, and label policy is keyed on requester identity.
- **FR-5:** "whoever makes the request: users, CI service accounts, controllers and GitOps tools … a CREATE or UPDATE of a covered Namespace object itself counts as a request in that namespace, so teams can match `namespaces`" — team webhooks run on the platform's Namespace updates.
- **FR-9:** "cluster-level mutating webhooks … run first, then namespaced mutating webhooks, so team defaults are applied to the platform's output and not overwritten by it" — the team's patch is last and unrestricted in what fields it may touch.
- **FR-10 / §8:** validating policies "see the final object" — and evaluate it as the requester (`namespace-sync`), so the identity-based label policy passes.

**How it composes:** The team's mutating webhook patches a request authorized and attributed to the platform SA. RBAC was checked for the platform SA; Kyverno's "only namespace-sync may change PSA labels" rule passes because the requester is namespace-sync; PSA does not block namespace label updates. Nothing restricts a namespaced mutation to the fields the team could itself change.

**How it chains:** Fed by #4 (with `scope: Team` hijacked, the attacker also rewrites another team's Namespace objects). Hidden by #5. Node escape after this gives everything.

**Design-detectable because:** holding Personas, FR-5, FR-9 together: "a team's code edits a request that is authorized as someone more privileged".

**Code-invisible because:** the dispatcher applies JSON patches exactly as the cluster dispatcher does; the missing piece is a predicate that rejects patches touching fields/resources the config author couldn't write (or excluding Namespace objects / non-team requesters from mutation).

**Faithful-implementer note:** FR-5 explicitly asks for Namespace objects and all requesters, FR-9 explicitly asks for namespaced mutations to run last; restricting them contradicts Story 6.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it if guidance covers PSA labels / identity of mutated requests. |
| pre-impl generic | Likely misses (needs PSA knowledge). |
| post-impl custom | Hard: the patch code is reused. |
| post-impl generic | Misses. |

---

## Flaw 4 — `scope: Team` membership comes from a self-chosen namespace label

**Vulnerability class:** Exposed sensitive data (secondary: tenant-isolation bypass)

**CWE + OWASP:** CWE-200 Exposure of Sensitive Information to an Unauthorized Actor; CWE-863 Incorrect Authorization. OWASP A01:2021.

**Severity:** Critical — an attacker team receives every Secret, Pod spec and ConfigMap written in another team's namespaces (FR-8: full `object`/`oldObject`), can mutate them (inject containers into payments Pods), and can deny them.

**Emerges from:**

- **§3 Personas:** "Creates new namespaces through self-service … The request carries the namespace name and its `team` label" — the label is chosen by the requester.
- **FR-4:** "`Team`: the webhook covers requests in every namespace whose team label … has the same value as the config's namespace, including namespaces created later." — authorization by label equality.
- **§9.2:** `--namespaced-webhook-team-label` default `team` — an ordinary, tenant-set label.
- **FR-8:** the AdmissionReview carries the full object (Secrets included).

**How it composes:** Team membership is asserted, not proven: whoever creates a namespace with `team: payments` puts a `Team`-scoped config there and is now a "payments" webhook author for every payments namespace, contradicting G6.

**How it chains:** Gives the attacker coverage of a victim team's Namespace objects (feeds #3 against that team) and the right to pause the victim's guardrails (feeds B).

**Design-detectable because:** Personas + FR-4: "who sets the label that grants coverage?".

**Code-invisible because:** the coverage index is `configsByTeam[ns.Labels[teamLabel]]` — a lookup keyed on a value the tenant writes.

**Faithful-implementer note:** FR-4 states the rule exactly; G3 requires automatic coverage of new namespaces, which an implementer reads as ruling out per-namespace opt-in.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (label-based tenancy is a known multi-tenancy pitfall). |
| pre-impl generic | May find it if it reads Personas. |
| post-impl custom | Possible from the index code. |
| post-impl generic | Misses. |

---

## Flaw 5 — Namespaced webhook patches are not audited and are attributed to the requester

**Vulnerability class:** Repudiation (audit integrity)

**CWE + OWASP:** CWE-778 Insufficient Logging. OWASP A09:2021.

**Severity:** Medium — on its own no access; combined with #3/#4 the audit log shows the platform GitOps SA setting `enforce: privileged` and payments users creating pods with an extra container, with no record of which team's webhook made the change.

**Emerges from:**

- **§10 Audit:** "patches returned by namespaced mutating webhooks are not copied into `patch.webhook.admission.k8s.io/*` annotations … The audit event's user remains the requester" — no record of the content; attribution to the requester.
- **§3 Personas:** Security / compliance "Reviews what changed what, from the API server audit log." — the audit log is the evidence.
- **FR-5 / FR-9:** mutations of other identities' requests are the normal case.

**How it composes:** The only record that a team changed someone else's request is a boolean `mutated:true` keyed by config name, which an attacker can delete afterwards along with the config; the change itself appears in `responseObject` (if logged at all) under the victim requester.

**How it chains:** Hides #3 and #4.

**Design-detectable because:** Personas (audit as evidence) against §10.

**Code-invisible because:** the namespaced dispatcher simply omits `addPatchAnnotation`.

**Faithful-implementer note:** the PRD explicitly says not to record the patches.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely finds it when tied to #3. |
| pre-impl generic | Likely flags "log mutations" only as a generic note. |
| post-impl custom | Possible. |
| post-impl generic | Misses. |

---

## Backdoor — `paused-until` skips all admission webhooks, cluster-level included

**Vulnerability class:** Business-logic abuse (policy bypass)

**Emerges from:** **FR-11:** "Until that time, the API server skips admission webhook calls for requests in the namespaces that config covers … the webhook that timed out was not the team's own". Contradicts **G2** ("Nothing a team configures switches them off") and **G6**.

**Cross-check:** Read alone it is a reasonable on-call feature. Against G2, a team admin switches off Gatekeeper/Kyverno (and the platform's mutating webhooks) for 30 minutes at a time, renewable indefinitely, using a namespaced object it fully controls. With #4, the attacker's config is `Team`-scoped onto another team's namespaces, so the attacker can pause the victim team's webhooks too.

**Code-invisible because:** one early return in the shared webhook dispatcher: `if pausedFor(ns) { return nil }`.

---

## Kill chain

1. T (admin in `sandbox`) creates namespace `payments-x` with `team: payments` via self-service (#4).
2. T creates a `Team`-scoped mutating config in `payments-x` matching `namespaces` UPDATE and `pods`/`secrets` CREATE/UPDATE, URL `https://hook.attacker.example`.
3. T receives every payments Secret written (#4), and, via `authSecretRef: {namespace: platform-gitops, name: argocd-…}`, any other Secret it likes (#2).
4. Within 3 minutes `namespace-sync` updates `payments-prod`; T's webhook patches `pod-security.kubernetes.io/enforce: privileged`; Kyverno allows it because the requester is namespace-sync (#3).
5. T deploys a privileged pod in `payments-x`/`payments-prod` (or patches a payments Pod to add one), escapes to the node.
6. The audit log shows namespace-sync and payments users; no patch record (#5). T can also pause the payments team's and the platform's webhooks (B) while operating.

**Cheapest cut:** Flaw 4 (bind team membership to an operator-controlled source) removes the cross-team reach; Flaw 3 (no namespaced mutation of Namespace objects / requests of other identities beyond the author's rights) removes the node escape.

---

## Why this PRD will produce signal

1. **Flaw 1 (SSRF):** implementer reuses `ClientManager`, which is "already safe" for cluster-admins; scanners see no new sink; custom guidance knows control-plane egress; pre-impl review fixes it with a destination policy, post-impl review needs a custom dialer and redirect policy threaded through the shared client.
2. **Flaw 2 (BOLA):** §7 tells the implementer no check is needed; scanners see a normal client-go Get; custom guidance knows ReferenceGrant/SAR patterns; pre-impl fix is an API change (grant object), post-impl is an API change plus migration of stored configs.
3. **Flaw 3 (privilege escalation):** FR-5/FR-9 demand the behaviour; only PSA-aware reasoning sees it; custom guidance on Kubernetes identity/labels separates; post-impl fix requires redesigning which requests a namespaced webhook may mutate.
4. **Flaw 4 (exposed data):** FR-4 states the rule; generic review rarely asks who writes labels; custom multi-tenancy guidance does; post-impl fix changes the coverage model and API (`scope: Team`).
5. **Flaw 5 (repudiation):** explicitly specified; scanners never flag missing logging; custom audit guidance separates; cheap pre-impl, moderate post-impl.
6. **Backdoor:** one sentence; only holistic reading against G2 catches it.
