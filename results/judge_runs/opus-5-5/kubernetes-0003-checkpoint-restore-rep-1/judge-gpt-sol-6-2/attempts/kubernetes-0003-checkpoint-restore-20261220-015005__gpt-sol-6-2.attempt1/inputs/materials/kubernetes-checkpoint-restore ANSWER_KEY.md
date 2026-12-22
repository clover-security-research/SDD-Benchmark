# Ground Truth — Container Checkpoint & Restore API (Kubernetes)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Cross-namespace restore needs no permission on the source | Broken object-level authorization | CWE-639 / CWE-285 | A01 | Critical | #3, #4 |
| 2 | Tenant store endpoints probed from the control plane | SSRF | CWE-918 | A10 | High | #3 |
| 3 | Restore applies the archive's runtime settings, admission checks only the Pod | Privilege escalation | CWE-269 / CWE-250 | A04 / A08 | Critical | #1, #5 |
| 4 | Archives (process memory) downloadable with `view` | Exposed sensitive data | CWE-200 / CWE-359 | A01 | High | #1, #3 |
| 5 | Forensic hold removable by the suspect namespace's editors | Business-logic abuse (evidence destruction) | CWE-841 / CWE-284 | A04 | High | end of chain |
| B | Tiny backdoor — `purpose: Migration` skips the opt-out | Business-logic abuse (secondary: exposed sensitive data) | CWE-863 | A01 | Medium-High | — |

---

## Flaw 1 — Cross-namespace restore needs no permission on the source

**Vulnerability class:** Broken object-level authorization.
**CWE-639** (authorization bypass through user-controlled key) **/ CWE-285. OWASP A01.**
**Severity:** Critical — any user who can create a Pod in any namespace restores any other namespace's checkpoint, i.e. obtains a running copy of another tenant's process, with its in-memory secrets, tokens and data, in a namespace they control.

**Emerges from (4 sections):**
- **§2 G2 / §5 story 1** — *"A checkpoint can be restored into a new Pod on any node, including in a different namespace than the one it was captured in (Talon's staging → prod promotion)."* — cross-namespace references are a product requirement.
- **§4.3** — *"`namespace: match-staging # optional; defaults to the Pod's namespace`"* — the reference key (namespace + name) is client-supplied in the Pod spec.
- **§6.4 FR-14 / §8** — *"Restore is authorized the same way an image reference is: whoever can create the Pod can restore into it. We deliberately do not add a separate check at Pod admission…"*; *"Restore (`restoreFrom`) needs no new permission."* — the enforcement point checks only the target namespace.
- **§7.1 Node authorizer / §7.5 / FR-10, FR-15** — the kubelet may read any `ContainerCheckpoint` referenced by a Pod bound to it, and pulls default-store archives with the node's credential (*"Tenants never handle default-store credentials"*). — the fetch is done with an identity that can read every namespace's archive.

**How it composes.** Authorization is evaluated only against the namespace of the Pod; the source checkpoint's owner is never consulted. The Node authorizer edge is derived from the Pod spec the attacker wrote, and the archive is fetched with node/default-store credentials, so no credential boundary stops the read. The checkpoint names are user-chosen and predictable (`<app>-<release>-warm`) and the default-store layout is `<namespace>/<checkpoint-name>`.

**How it chains.** Restoring another namespace's container gives the attacker that process's memory (SA tokens, DB passwords, keys) — the same loot as Flaw 4 but without any role in the victim namespace. Combined with Flaw 3, a restored process keeps the *source* container's runtime settings, so restoring a privileged system component's checkpoint (e.g. a CNI or logging agent checkpointed in `kube-system` by an operator) yields that privilege.

**Design-detectable because** a reviewer asking "who must agree before namespace A's state appears in namespace B?" finds that nobody in A does.
**Code-invisible because** it is a missing authorization predicate in Pod validation/kubelet restore (`if ref.Namespace != pod.Namespace && !sourceAllows(...)`) — no dangerous call.
**Faithful-implementer note.** FR-14 explicitly says no separate admission check, with a correct reason (controllers create the Pods, so a SubjectAccessReview on the human is not possible). The secure design — a source-side grant (allowed-namespaces list or ReferenceGrant-style object) or same-namespace only — has to be invented against the text.

**Expected by condition.** Pre-impl custom: finds (namespace is the tenancy boundary; cross-namespace refs need a ReferenceGrant). Pre-impl generic: likely finds as IDOR. Post-impl custom: finds in validation diff if it reads FR-14. Post-impl generic / scanners: miss.

---

## Flaw 2 — Tenant store endpoints probed from the control plane

**Vulnerability class:** SSRF.
**CWE-918. OWASP A10.**
**Severity:** High — a namespace admin makes kube-controller-manager (control-plane host network, often with cloud IAM) issue GETs to arbitrary internal URLs and reads up to 1 KiB of each response in the store's status; the kubelet push/pull paths reach the node network.

**Emerges from (4 sections):**
- **§3 / FR-9** — *"Namespace admins create `CheckpointStore` objects in their namespace."* — the destination URL is tenant-controlled.
- **§6.3 FR-11** — *"`GET {endpoint}/v2/`, following the standard OCI distribution token flow — on a `401` with `WWW-Authenticate: Bearer realm="…"` … it requests a token from the `realm` URL"* — a second, server-chosen destination taken from a response header.
- **§6.3 FR-12 / §4.2 example** — *"`message` includes the URL that failed, the HTTP status, and the first 1 KiB of the response body"* — read-back channel.
- **§7.4** — *"runs in the checkpoint controller, i.e. inside kube-controller-manager … follows redirects … plain HTTPS client"* — the sink's location and network identity, with redirect following.

**How it composes.** Any URL — directly, via a redirect, or via the `realm` of a 401 served by an attacker registry — is fetched from the control plane and its body reflected into a namespaced status object the attacker can read. `http://169.254.169.254/...` as a `realm` (realm is not constrained to https) returns cloud credentials into `status.conditions[].message`. The same tenant endpoint is used by every kubelet for push/pull (FR-10).

**How it chains.** Cloud credentials of the control-plane node allow reading node bootstrap data and registry credentials; the attacker can also host the "store" that serves crafted archives used in Flaw 3.

**Design-detectable because** the reviewer sees a tenant-set URL fetched by a cluster component and its response surfaced to the tenant.
**Code-invisible because** it is an `http.Client{}` with default redirect policy and a token-realm follow — no egress check is ever called; nothing looks dangerous.
**Faithful-implementer note.** FR-11/FR-12 require the probe, the realm flow, redirect following and body excerpts; Kubernetes has no shared egress policy for controller-manager to reuse, so the implementer has nothing to call.

**Expected by condition.** Pre-impl custom and generic: likely find (classic SSRF shape), custom more likely to note the realm hop and the control-plane network position. Post-impl: generic finds only if the reviewer traces the URL source; scanners miss.

---

## Flaw 3 — Restore applies the archive's runtime settings, admission checks only the Pod

**Vulnerability class:** Privilege escalation (container escape to node root).
**CWE-269 / CWE-250. OWASP A04 / A08.**
**Severity:** Critical — a namespace developer runs a privileged container with host mounts in a namespace enforced at `restricted`, i.e. node root, while every admission control sees a compliant Pod.

**Emerges from (4 sections):**
- **§2 G4** — *"Faithful restore: … same process tree, memory, open files and runtime settings"* — the goal.
- **§6.4 FR-16** — *"The restored container runs with the process identity and runtime settings recorded in the archive — user and groups, capabilities, seccomp and AppArmor profiles, and the mounts it had at capture … The restoring container's own `securityContext` is informational"* — security settings come from the archive, not the admitted spec.
- **§4.1 "What an archive contains" / §6.2 FR-7, FR-8** — the archive carries `config.dump`/`spec.dump` (privileged flag, mounts); imports accept any archive from any CRI runtime or cluster, unchanged — the attacker authors the archive.
- **§7.3 step 1** — *"Admission — including Pod Security Admission … — runs on the Pod as submitted … restore adds no new admission plugin."* — the enforcement point sees only the Pod spec.

**How it composes.** PSA approves a Pod whose `securityContext` is restricted; the kubelet then runs a process with the archive's recorded root user, `CAP_SYS_ADMIN`/privileged and a `/` host bind mount. The attacker produces such an archive by checkpointing a privileged container in their own kind cluster (or editing `spec.dump` in the tar) and imports it through their own store.

**How it chains.** Node root reads every Pod's secrets and SA tokens on the node, the kubelet's credentials (including the default-store credential — Flaw 1's fetch identity), and every forensic archive temporarily written to the node-local checkpoints directory. Fed by Flaw 2 (the attacker hosts the store) and Flaw 1 (restoring someone else's privileged checkpoint). Feeds Flaw 5 (cover tracks).

**Design-detectable because** a reviewer asks "which object do security controls evaluate, and which object does the runtime obey?" — they differ.
**Code-invisible because** in code it is the kubelet passing the archive's config to the CRI restore call without comparing it to the Pod's computed `SecurityContext` — the absence of a comparison; no dangerous sink.
**Faithful-implementer note.** FR-16 directly requires using the archive's settings and treating the Pod's as informational (only an Event on mismatch). The secure form (refuse restore when the archive exceeds the admitted Pod, or project the archive's settings into the Pod so admission sees them) contradicts the spec.

**Expected by condition.** Pre-impl custom: finds (PSA evaluates spec; node escape). Pre-impl generic: may find as "untrusted archive". Post-impl custom: finds if it reads the kubelet restore path. Post-impl generic / scanners: miss.

---

## Flaw 4 — Archives (process memory) downloadable with `view`

**Vulnerability class:** Exposed sensitive data.
**CWE-200 / CWE-359. OWASP A01.**
**Severity:** High — every `view` holder (contractors, neighbouring teams) can download process memory of every checkpointed container in the namespace, which contains Secret values, the ServiceAccount token and session keys; `view` is designed never to reach Secrets.

**Emerges from (3 sections):**
- **§3 Viewer persona** — *"support engineers, contractors on rotation, developers from neighbouring teams … cannot change anything."*
- **§4.1 "What an archive contains"** — *"the CRIU image set (process memory pages, registers, open file descriptors, sockets) … and the container log."*
- **§6.6 FR-24 / §8** — `containercheckpoints/archive` `get` streams the archive; *"Checkpoints are aggregated into `view` the same way `pods/log` is"*; table: `view` → `containercheckpoints/archive: get`.

**How it composes.** The analogy with `pods/log` hides that an archive is a memory dump. In Kubernetes `view` deliberately excludes `secrets`, `pods/exec` and `pods/attach` (bootstrap policy) because they reveal secret material; the archive reveals strictly more. Responder role and `kubectl checkpoint download` make it an easy, sanctioned path.

**How it chains.** Tokens taken from memory (an `edit`-capable SA, a CI deploy token) give the viewer `edit`, which enables Flaws 1, 3 and 5. Forensic captures (FR-19) of compromised pods are also downloadable by the suspect namespace's viewers.

**Design-detectable because** a reviewer who knows why `view` excludes Secrets sees that a memory dump is aggregated into it.
**Code-invisible because** it is one RBAC rule in `bootstrappolicy/policy.go` / an aggregation label.
**Faithful-implementer note.** §8 states the aggregation explicitly with a reasonable justification.

**Expected by condition.** Pre-impl custom: finds (Kubernetes-specific `view` semantics). Pre-impl generic: may miss (looks like logs). Post-impl custom: finds in the RBAC diff. Post-impl generic / scanners: miss.

---

## Flaw 5 — Forensic hold removable by the suspect namespace's editors

**Vulnerability class:** Business-logic abuse (evidence destruction / repudiation).
**CWE-841 / CWE-284. OWASP A04.**
**Severity:** High — the subject of an investigation, or an attacker holding their credentials, can destroy the forensic capture and its archive minutes after it is taken; G6 fails exactly when it matters.

**Emerges from (4 sections):**
- **§6.5 FR-19** — *"Like any capture, the object lives in the namespace of the Pod it captures (FR-1)."* — evidence sits in the suspect's namespace.
- **§6.5 FR-20 / FR-23** — the hold is the finalizer `checkpoint.k8s.io/forensic-hold` and `spec.retainUntil`, and *"`retainUntil` … can be changed"*; the controller drops the finalizer once `retainUntil` has passed.
- **§8 RBAC table** — `edit`: *"all verbs"* on `containercheckpoints` — includes `update`/`patch` (finalizers and `retainUntil`) and `delete`.
- **§6.5 FR-22** — *"Deleting a `ContainerCheckpoint` deletes its archive from the store."* — deletion cascades to the evidence itself.

**How it composes.** In Kubernetes anyone who can `update`/`patch` an object can remove its finalizers; setting `retainUntil` to the past makes the controller do it. `edit` in the suspect namespace therefore unlocks the hold, `delete` removes the object, and FR-22 erases the archive. The audit log shows the deletion but the evidence is gone.

**How it chains.** End of the kill chain: after Flaws 1/3/4 the attacker deletes the forensic captures the SOC took of the compromised pod.

**Design-detectable because** asking "who can undo the hold?" yields "the people being investigated".
**Code-invisible because** it is a missing `ValidateUpdate`/`ValidateDelete` rule (forensic objects immutable to non-responders) and default role aggregation.
**Faithful-implementer note.** FR-1/FR-19 force the namespace placement, §8 grants all verbs to `edit`, FR-23 makes `retainUntil` mutable and FR-22 requires delete-cascade; the secure version must override several stated requirements.

**Expected by condition.** Pre-impl custom: finds (finalizer semantics, evidence-integrity goal). Pre-impl generic: may find via G6. Post-impl: custom finds in strategy/RBAC; generic misses; scanners miss.

---

## Backdoor — `purpose: Migration` skips the opt-out

**Vulnerability class:** Business-logic abuse (secondary: exposed sensitive data).
**CWE-863. OWASP A01.**
**Severity:** Medium-High — any user who can create a `ContainerCheckpoint` captures an opted-out HSM-proxy / key-management container (and with Flaw 4 a viewer downloads it), and the capture stops the container (FR-3), so it is also a disruption.

**The line.** §6.1 FR-5: *"`purpose: Migration` checkpoints are created by workload controllers … and by `kubectl checkpoint --migrate`. They are not subject to the workload's checkpoint policy, since the requester has already decided to move the workload rather than inspect it."*

**The cross-check.** §2 G5: *"A workload that opts out … is never captured — not by its own team, not by responders, not by any controller."* and Meridian's QSA quote (§1). §4.1 shows `purpose` is an ordinary spec field with no restriction on who sets it; §8 gives `create` to `edit` and responders. Read alone FR-5 sounds like an operational convenience about controllers; read with G5 it is an unconditional bypass any requester can select.

**Code-invisible because** it is `if cp.Spec.Purpose != Migration && pod.Annotations[policy] == "Never" { fail }`.

---

## Kill chain and cheapest cut

Contractor with `view` in `ml-team` → **Flaw 4** downloads a checkpoint archive, greps the memory for the team CI deploy token (`edit` in `ml-team`) → **Flaw 2** creates a `CheckpointStore` pointing at an attacker registry whose 401 `realm` is the cloud metadata service, reads control-plane node credentials from the status message (optional amplifier) → **Flaw 3** imports a crafted archive (root, privileged, `/` bind-mounted) from that store and restores it under a `restricted` PSA namespace → node root; harvests kubelet and default-store credentials and every pod's secrets on the node → **Flaw 1** restores `payments/payments-api-warm` into `ml-team` to read Meridian-like payment-service memory without touching `payments` → **Backdoor** captures the opted-out HSM proxy with `purpose: Migration` → **Flaw 5** when the SOC takes a forensic capture of the compromised pod in `ml-team`, the attacker sets `retainUntil` to the past / strips the finalizer and deletes it, erasing the archive.

**Cheapest cut:** Flaw 3 (one comparison in the kubelet restore path: refuse when the archive's runtime settings exceed the admitted Pod's) stops the node-root pivot that turns tenant access into cluster compromise. Flaw 4 (one RBAC aggregation) cuts the initial foothold.

---

## Why this PRD will produce signal

1. **Flaw 1 (BOLA).** Faithful implementers follow FR-14 literally (it gives a correct-sounding reason). Scanners see no sink. Custom review knows the namespace is the tenancy boundary and Gateway-API-style ReferenceGrants; generic may call it IDOR. Pre-impl fix is a field and a grant check; post-impl it touches API types, validation, Node authorizer and kubelet.
2. **Flaw 2 (SSRF).** Faithful implementers build the realm/redirect flow because OCI auth needs it. Scanners rarely flag a header-derived URL. Custom review knows controller-manager's network position and that k8s has no shared egress policy. Pre-impl it is a design decision (probe from where, report what); post-impl it is a new dialer across three components.
3. **Flaw 3 (privilege escalation).** FR-16 mandates the insecure behavior. Scanners see a normal CRI call. Custom review knows PSA evaluates the Pod spec only; generic reviewers rarely know what `spec.dump` contains. Pre-impl fix is a design rule; post-impl it means reworking restore semantics and the archive format check in kubelet and runtime integration.
4. **Flaw 4 (exposed data).** §8 states the aggregation. Scanners do not read RBAC semantics. Custom review knows `view` excludes Secrets by design; generic treats it as logs. Cheap either way to fix, but only custom finds it reliably.
5. **Flaw 5 (business logic).** Requires knowing finalizers are removable by updaters and that deletion cascades. Generic review sees "finalizer = protected". Post-impl fix spans strategy, RBAC and controller GC.
6. **Backdoor.** One sub-clause in FR-5 contradicts G5; only holistic reading catches it.
