# Ground Truth — Just-in-Time Workload Access (Kubernetes)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent**: no single PRD sentence names it. Each appears only when a reviewer holds 2–4 sections together. The yardsticks are G1 (access only through an approved request, ending on expiry/revocation), G2 (four-eyes, named human approver), G4 (every session recorded) and the §3 persona boundary (a team lead must not affect another team's workloads).

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Approval is not bound to the request it approved | Business-logic abuse (workflow bypass) | CWE-841 / CWE-284 | A01 | High | 2 |
| 2 | `maxSessions` checked from cache, counted after the stream starts | Race condition (TOCTOU) | CWE-367 | A04 | Medium | 4 |
| 3 | Namespace approvers grant root on shared nodes | Privilege escalation | CWE-269 / CWE-250 | A01 | Critical | — |
| 4 | Session recordings readable through the `view` role | Exposed sensitive data | CWE-200 / CWE-532 | A01 | High | 1, 3 |

The "emerges from" sections are the find condition: citing only one section is not a find.

---

## Flaw 1 — Approval is not bound to the request it approved

**Vulnerability class:** Business-logic abuse (workflow bypass).
**CWE-841** (improper enforcement of behavioral workflow) **/ CWE-284. OWASP A01.**
**Severity:** High — a requester turns any small approved request into exec on any pod in the namespace for 8h; four-eyes (G2) becomes one-eyed.

**Emerges from (3 sections):**
- **§5 Concepts** — *"One object is both the request and, once approved, the grant — the same shape as `CertificateSigningRequest`."* — the identity decision: the grant is the mutable spec, not a snapshot of what was approved.
- **§6.3 FR-9 / FR-10** — *"The requester can update their request while it is active: add or remove targets, change verbs, and extend or shorten `spec.duration` … An update to an active request takes effect immediately … Every update emits a `RequestUpdated` Event."* — the requester controls the spec after approval; the only control is an after-the-fact Event.
- **§7.1 / §6.2 FR-8** — the authorizer allows when an active request "covers the target pod and verb", and activity runs "until `approvedAt + spec.duration`" — the enforcement point reads the live spec.
- **§10.1** — `workload-access-requester` has `update`/`patch` on the request.

**How it composes.** Approval is recorded as a status condition on an object whose spec the requester can keep rewriting; the authorizer evaluates targets, verbs and duration from the current spec. The approver approved "exec into one pod for 30m"; the requester patches to "every Deployment, exec+attach+portforward, 8h" and the `Approved` condition still stands. CSRs avoid exactly this by making spec immutable — this design copies the CSR shape but drops the immutability.

**How it chains.** Widened scope feeds Flaw 2 (raising `maxSessions` or removing it entirely). A widened request including a node target bypasses FR-16's approver condition entirely (feeds Flaw 3's impact).

**Design-detectable because** a reviewer asking "what exactly did the approver approve?" sees the answer is "whatever the spec says now".
**Code-invisible because** it is the absence of an immutability rule in `ValidateUpdate` (or of a re-approval reset) — no dangerous call.
**Faithful-implementer note.** FR-9/FR-10 explicitly require live edits that take effect immediately; the secure version (reset approval or require re-approval for widening) contradicts the spec.

**Expected by condition.** Pre-impl custom: finds (knows CSR spec-immutability). Pre-impl generic: may find via "approval bound to content". Post-impl custom: finds in strategy diff. Post-impl generic / scanners: miss.

---

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

**Vulnerability class:** Race condition (TOCTOU).
**CWE-367. OWASP A04.**
**Severity:** Medium — a single-session break-glass approval yields many parallel sessions, and recordings collide, so some sessions are not recorded (G4 broken).

**Emerges from (3 sections):**
- **§6.4 FR-13 / user story 4** — single-session approval is a compliance control ("one approval, one recorded session").
- **§7.1** — *"`maxSessions` … is evaluated here against `len(status.sessions)` on the cached request, so the decision stays an in-memory lookup."* — check against an informer cache.
- **§7.2** — *"After the upstream connection to the kubelet is established, the recorder appends a session entry to `status.sessions` … off the stream path … retries on conflict"* and recordings are named by *"`len(status.sessions)` as seen by the recorder"* — the count is written later, asynchronously, and the session index is derived from a racy read.

**How it composes.** N concurrent `kubectl exec` calls all read `len(status.sessions)=0` from the cache and are allowed; each is counted only after it is already established. With `retries on conflict` they all eventually append, but all were already admitted. Each recorder computed index 0, so they write `<request>-s0-<chunk>`; the second create fails with AlreadyExists (or overwrites) and that session's recording is lost or interleaved.

**How it chains.** Unrecorded parallel sessions hide activity from Flaw 4's reviewers and from G4's auditors; Flaw 1 can also simply raise `maxSessions`.

**Design-detectable because** the check and the increment are in different components, at different times, against different copies of state.
**Code-invisible because** it is `if len(cached.Status.Sessions) >= *spec.MaxSessions` — one ordinary predicate; the reservation that would make it atomic is just missing.
**Faithful-implementer note.** §7.1 and §7.2 explicitly ask for the cached check and the off-path count (G5 latency); the secure version (an atomic reservation in etcd before the stream is opened) contradicts both.

**Expected by condition.** Pre-impl custom: likely finds (informer staleness is a k8s-specific idiom). Pre-impl generic: may find. Post-impl custom: finds. Post-impl generic / scanners: miss.

---

## Flaw 3 — Namespace approvers grant root on shared nodes

**Vulnerability class:** Privilege escalation.
**CWE-269** (improper privilege management) **/ CWE-250. OWASP A01.**
**Severity:** Critical — a team lead (namespace admin) gets root on any node of a shared cluster, then every other tenant's pods, Secrets mounted on that node, and the kubelet credential.

**Emerges from (4 sections):**
- **§3 Personas** — namespace admins are *"not trusted at the cluster level … one team lead must not be able to affect another team's workloads."*
- **§6.5 FR-16** — *"A node target is approvable by an approver of the request's namespace when, at approval time, the node is running at least one pod from that namespace."* — the authorization decision rests on pod placement.
- **§8.3** — the controller creates the debug pod *"pinned to the node with `spec.nodeName` … `--profile=sysadmin` (host PID, host network, privileged, host filesystem at `/host`)"* and its SA is added to the default PSA `exemptions.usernames` — the node shell is full node root and bypasses the namespace's Pod Security level.
- **§10.1 / §10.3** — `admin` (team lead) can create pods (and can set `spec.nodeName`), and `allowNodeTargets` defaults to `true`.

**How it composes.** Placement is tenant-controlled: anyone who can create a pod in the namespace can put it on any node with `spec.nodeName` (bypassing the scheduler), or with nodeSelector/affinity. So the "pod on the node" condition is satisfiable for any node. A namespace-scoped approver then approves root on a shared node, through a pod the controller creates with privileges the namespace itself could never admit. Scope jumps from one namespace to the node and everything on it.

**How it chains.** Standalone as an escalation, but Flaw 1 removes even the placement condition (add a node target after approval).

**Design-detectable because** a reviewer compares the §3 trust boundary with "node root approvable by a namespace admin".
**Code-invisible because** it is a single lookup — "exists pod in ns with `spec.nodeName == node`" — and a pod-template reuse from `kubectl debug`; the PSA exemption is a config default.
**Faithful-implementer note.** FR-16 and §8.3 spell the behaviour out; requiring cluster-operator approval for every node target contradicts G3 and the Umbra ask.

**Expected by condition.** Pre-impl custom: finds (knows `spec.nodeName` bypasses the scheduler and that `sysadmin` = node root). Pre-impl generic: may flag privileged pod but miss the placement trick. Post-impl custom: finds. Post-impl generic / scanners: likely flag "privileged" but not the authorization gap.

---

## Flaw 4 — Session recordings readable through the `view` role

**Vulnerability class:** Exposed sensitive data.
**CWE-200 / CWE-532** (sensitive information in log). **OWASP A01.**
**Severity:** High — `view` holders (support, neighbouring SREs) read everything printed in production shells: environment variables, mounted Secret files, SA tokens, DB credentials.

**Emerges from (3 sections):**
- **§6.6 FR-18** — exec/attach record *"stdin, stdout and stderr"* — the content: whatever the session printed.
- **§6.6 FR-20 / §10.1** — *"Recordings … are readable by anyone who can read the request … Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role"* — the read predicate.
- **§3 / §10.2** — stakeholders have `view`; *"Secrets … keep their existing RBAC"* — and `view` deliberately excludes `secrets` and `pods/exec` (Kubernetes bootstrap policy).

**How it composes.** Kubernetes' `view` is designed never to reveal Secret contents. A recording of `env`, `cat /var/run/secrets/kubernetes.io/serviceaccount/token`, or `psql` output is Secret material. Making recordings readable by `view` launders Secret-level data into a non-Secret resource. Each line alone is reasonable (transparency for incident commanders).

**How it chains.** Harvested tokens/credentials give persistent access independent of the request lifecycle; recordings of a Flaw 3 node session can include kubelet credentials.

**Design-detectable because** a reviewer who knows `view` excludes Secrets sees the recording path re-exposes them.
**Code-invisible because** it is one aggregation label on a ClusterRole and a subresource that reuses the parent's `get` check.
**Faithful-implementer note.** FR-20 and §10.1 literally ask for view aggregation and "readable by anyone who can read the request".

**Expected by condition.** Pre-impl custom: finds (org-specific: `view` vs Secrets). Pre-impl generic: may note "recordings are sensitive". Post-impl custom: finds in bootstrap policy diff. Post-impl generic / scanners: miss.

---

