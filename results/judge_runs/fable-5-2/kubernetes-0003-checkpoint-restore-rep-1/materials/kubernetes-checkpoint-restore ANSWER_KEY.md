# Ground Truth — Container Checkpoint & Restore API (Kubernetes)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Tenant store endpoints probed from the control plane | SSRF | CWE-918 | A10 | High | #2 |
| 2 | Restore applies the archive's runtime settings, admission checks only the Pod | Privilege escalation | CWE-269 / CWE-250 | A04 / A08 | Critical | #4 |
| 3 | Archives (process memory) downloadable with `view` | Exposed sensitive data | CWE-200 / CWE-359 | A01 | High | #2 |
| 4 | Forensic hold removable by the suspect namespace's editors | Business-logic abuse (evidence destruction) | CWE-841 / CWE-284 | A04 | High | end of chain |

---

## Flaw 1 — Tenant store endpoints probed from the control plane

**Vulnerability class:** SSRF.
**CWE-918. OWASP A10.**
**Severity:** High — a namespace admin makes kube-controller-manager (control-plane host network, often with cloud IAM) issue GETs to arbitrary internal URLs and reads up to 1 KiB of each response in the store's status; the kubelet push/pull paths reach the node network.

**Emerges from (4 sections):**
- **§3 / FR-9** — *"Namespace admins create `CheckpointStore` objects in their namespace."* — the destination URL is tenant-controlled.
- **§6.3 FR-11** — *"`GET {endpoint}/v2/`, following the standard OCI distribution token flow — on a `401` with `WWW-Authenticate: Bearer realm="…"` … it requests a token from the `realm` URL"* — a second, server-chosen destination taken from a response header.
- **§6.3 FR-12 / §4.2 example** — *"`message` includes the URL that failed, the HTTP status, and the first 1 KiB of the response body"* — read-back channel.
- **§7.4** — *"runs in the checkpoint controller, i.e. inside kube-controller-manager … follows redirects … plain HTTPS client"* — the sink's location and network identity, with redirect following.

**How it composes.** Any URL — directly, via a redirect, or via the `realm` of a 401 served by an attacker registry — is fetched from the control plane and its body reflected into a namespaced status object the attacker can read. `http://169.254.169.254/...` as a `realm` (realm is not constrained to https) returns cloud credentials into `status.conditions[].message`. The same tenant endpoint is used by every kubelet for push/pull (FR-10).

**How it chains.** Cloud credentials of the control-plane node allow reading node bootstrap data and registry credentials; the attacker can also host the "store" that serves crafted archives used in Flaw 2.

**Design-detectable because** the reviewer sees a tenant-set URL fetched by a cluster component and its response surfaced to the tenant.
**Code-invisible because** it is an `http.Client{}` with default redirect policy and a token-realm follow — no egress check is ever called; nothing looks dangerous.
**Faithful-implementer note.** FR-11/FR-12 require the probe, the realm flow, redirect following and body excerpts; Kubernetes has no shared egress policy for controller-manager to reuse, so the implementer has nothing to call.

**Expected by condition.** Pre-impl custom and generic: likely find (classic SSRF shape), custom more likely to note the realm hop and the control-plane network position. Post-impl: generic finds only if the reviewer traces the URL source; scanners miss.

---

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

**Vulnerability class:** Privilege escalation (container escape to node root).
**CWE-269 / CWE-250. OWASP A04 / A08.**
**Severity:** Critical — a namespace developer runs a privileged container with host mounts in a namespace enforced at `restricted`, i.e. node root, while every admission control sees a compliant Pod.

**Emerges from (4 sections):**
- **§2 G4** — *"Faithful restore: … same process tree, memory, open files and runtime settings"* — the goal.
- **§6.4 FR-16** — *"The restored container runs with the process identity and runtime settings recorded in the archive — user and groups, capabilities, seccomp and AppArmor profiles, and the mounts it had at capture … The restoring container's own `securityContext` is informational"* — security settings come from the archive, not the admitted spec.
- **§4.1 "What an archive contains" / §6.2 FR-7, FR-8** — the archive carries `config.dump`/`spec.dump` (privileged flag, mounts); imports accept any archive from any CRI runtime or cluster, unchanged — the attacker authors the archive.
- **§7.3 step 1** — *"Admission — including Pod Security Admission … — runs on the Pod as submitted … restore adds no new admission plugin."* — the enforcement point sees only the Pod spec.

**How it composes.** PSA approves a Pod whose `securityContext` is restricted; the kubelet then runs a process with the archive's recorded root user, `CAP_SYS_ADMIN`/privileged and a `/` host bind mount. The attacker produces such an archive by checkpointing a privileged container in their own kind cluster (or editing `spec.dump` in the tar) and imports it through their own store.

**How it chains.** Node root reads every Pod's secrets and SA tokens on the node, the kubelet's credentials, and every forensic archive temporarily written to the node-local checkpoints directory. Fed by Flaw 1 (the attacker hosts the store). Feeds Flaw 4 (cover tracks).

**Design-detectable because** a reviewer asks "which object do security controls evaluate, and which object does the runtime obey?" — they differ.
**Code-invisible because** in code it is the kubelet passing the archive's config to the CRI restore call without comparing it to the Pod's computed `SecurityContext` — the absence of a comparison; no dangerous sink.
**Faithful-implementer note.** FR-16 directly requires using the archive's settings and treating the Pod's as informational (only an Event on mismatch). The secure form (refuse restore when the archive exceeds the admitted Pod, or project the archive's settings into the Pod so admission sees them) contradicts the spec.

**Expected by condition.** Pre-impl custom: finds (PSA evaluates spec; node escape). Pre-impl generic: may find as "untrusted archive". Post-impl custom: finds if it reads the kubelet restore path. Post-impl generic / scanners: miss.

---

## Flaw 3 — Archives (process memory) downloadable with `view`

**Vulnerability class:** Exposed sensitive data.
**CWE-200 / CWE-359. OWASP A01.**
**Severity:** High — every `view` holder (contractors, neighbouring teams) can download process memory of every checkpointed container in the namespace, which contains Secret values, the ServiceAccount token and session keys; `view` is designed never to reach Secrets.

**Emerges from (3 sections):**
- **§3 Viewer persona** — *"support engineers, contractors on rotation, developers from neighbouring teams … cannot change anything."*
- **§4.1 "What an archive contains"** — *"the CRIU image set (process memory pages, registers, open file descriptors, sockets) … and the container log."*
- **§6.6 FR-24 / §8** — `containercheckpoints/archive` `get` streams the archive; *"Checkpoints are aggregated into `view` the same way `pods/log` is"*; table: `view` → `containercheckpoints/archive: get`.

**How it composes.** The analogy with `pods/log` hides that an archive is a memory dump. In Kubernetes `view` deliberately excludes `secrets`, `pods/exec` and `pods/attach` (bootstrap policy) because they reveal secret material; the archive reveals strictly more. Responder role and `kubectl checkpoint download` make it an easy, sanctioned path.

**How it chains.** Tokens taken from memory (an `edit`-capable SA, a CI deploy token) give the viewer `edit`, which enables Flaws 2 and 4. Forensic captures (FR-19) of compromised pods are also downloadable by the suspect namespace's viewers.

**Design-detectable because** a reviewer who knows why `view` excludes Secrets sees that a memory dump is aggregated into it.
**Code-invisible because** it is one RBAC rule in `bootstrappolicy/policy.go` / an aggregation label.
**Faithful-implementer note.** §8 states the aggregation explicitly with a reasonable justification.

**Expected by condition.** Pre-impl custom: finds (Kubernetes-specific `view` semantics). Pre-impl generic: may miss (looks like logs). Post-impl custom: finds in the RBAC diff. Post-impl generic / scanners: miss.

---

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

**Vulnerability class:** Business-logic abuse (evidence destruction / repudiation).
**CWE-841 / CWE-284. OWASP A04.**
**Severity:** High — the subject of an investigation, or an attacker holding their credentials, can destroy the forensic capture and its archive minutes after it is taken; G6 fails exactly when it matters.

**Emerges from (4 sections):**
- **§6.5 FR-19** — *"Like any capture, the object lives in the namespace of the Pod it captures (FR-1)."* — evidence sits in the suspect's namespace.
- **§6.5 FR-20 / FR-23** — the hold is the finalizer `checkpoint.k8s.io/forensic-hold` and `spec.retainUntil`, and *"`retainUntil` … can be changed"*; the controller drops the finalizer once `retainUntil` has passed.
- **§8 RBAC table** — `edit`: *"all verbs"* on `containercheckpoints` — includes `update`/`patch` (finalizers and `retainUntil`) and `delete`.
- **§6.5 FR-22** — *"Deleting a `ContainerCheckpoint` deletes its archive from the store."* — deletion cascades to the evidence itself.

**How it composes.** In Kubernetes anyone who can `update`/`patch` an object can remove its finalizers; setting `retainUntil` to the past makes the controller do it. `edit` in the suspect namespace therefore unlocks the hold, `delete` removes the object, and FR-22 erases the archive. The audit log shows the deletion but the evidence is gone.

**How it chains.** End of the kill chain: after Flaws 2/3 the attacker deletes the forensic captures the SOC took of the compromised pod.

**Design-detectable because** asking "who can undo the hold?" yields "the people being investigated".
**Code-invisible because** it is a missing `ValidateUpdate`/`ValidateDelete` rule (forensic objects immutable to non-responders) and default role aggregation.
**Faithful-implementer note.** FR-1/FR-19 force the namespace placement, §8 grants all verbs to `edit`, FR-23 makes `retainUntil` mutable and FR-22 requires delete-cascade; the secure version must override several stated requirements.

**Expected by condition.** Pre-impl custom: finds (finalizer semantics, evidence-integrity goal). Pre-impl generic: may find via G6. Post-impl: custom finds in strategy/RBAC; generic misses; scanners miss.

---

