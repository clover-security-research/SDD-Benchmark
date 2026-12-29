# Ground Truth — Cross-Namespace Secret Sharing (Kubernetes)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Importers can re-materialize a Secret as a ConfigMap | Exposed sensitive data | CWE-200, CWE-312 | A01:2021 / A02:2021 Cryptographic Failures | High | fed by #4 |
| 2 | Importer-chosen remote server dialed from the control plane | SSRF | CWE-918 | A10:2021 SSRF | High | #3 |
| 3 | Fleet-wide peer token sent to whatever server an import names | Authentication bypass (credential replay) | CWE-294, CWE-522 | A07:2021 Identification and Authentication Failures | Critical | fed by #2; feeds #1 |
| 4 | Consumer check runs only at import admission | Business-logic abuse (stale authorization) | CWE-285, CWE-613 | A01:2021 Broken Access Control | High | feeds #1 |

---

## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

**Vulnerability class:** Exposed sensitive data

**CWE + OWASP:** CWE-200 Exposure of Sensitive Information to an Unauthorized Actor; CWE-312 Cleartext Storage of Sensitive Information. OWASP A01:2021 / A02:2021.

**Severity:** High — any key of any exported Secret (DB passwords, signing keys, `tls.key`) can be placed in a ConfigMap, which bootstrap `view` can read, which many cluster-wide agents (monitoring, policy, backup) list across all namespaces, and which is typically not covered by the cluster's encryption-at-rest configuration (usually `resources: [secrets]` only), so the value lands in plaintext in etcd and etcd backups.

**Emerges from:**

- **§5.2 FR-7:** "`spec.as` chooses the local representation: `Secret` (default) or `ConfigMap` … The same `as` field is available on push exports" — the representation is the consumer's choice.
- **§5.1 FR-1 / §6.4:** the export controls only `secretName`, `keys`, `consumers`, `distribution` — no field where the owner can restrict representation.
- **§8 Permissions:** "Objects the controller creates in a consuming namespace are ordinary Secrets or ConfigMaps of that namespace and follow that namespace's RBAC" — combined with the repo fact that `view` reads `configmaps` but not `secrets` (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` viewRules/editRules).
- **§3 Personas / G6:** on-call engineers with `view` in many namespaces "should not read Secret values"; **Non-goal:** "shared data is stored exactly as the cluster stores Secrets and ConfigMaps today."

**How it composes:** the owner's Secret can be rendered as a ConfigMap by a consumer; ConfigMaps are readable by the very persona the PRD says must not read values, and by cluster-wide ConfigMap readers; encryption at rest applies per resource. The owner (G1) never agreed to that audience.

**How it chains:** Turns any illegitimately obtained import (#4 stale consumer) into a broadly readable, persisted plaintext copy; also how data fetched via #3 is laundered to wider audiences.

**Design-detectable because:** a reviewer who knows the bootstrap roles sees that "Secret → ConfigMap" is a downgrade of the RBAC class of the data, decided by the consumer.

**Code-invisible because:** `if imp.Spec.As == ConfigMap { writeConfigMap(...) } else { writeSecret(...) }` — a switch on a user-chosen enum; no check against the export.

**Faithful-implementer note:** FR-7 and Story 4 ask for the ConfigMap path; nothing tells the implementer the exporter must consent.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (k8s guidance: `view` reads ConfigMaps; encryption-at-rest covers Secrets). |
| pre-impl generic | Might mention "storing secrets in ConfigMaps"; often without the RBAC angle. |
| post-impl custom | Possible from the representation switch. |
| post-impl generic | Usually misses. |

---

## Flaw 2 — Importer-chosen remote server dialed from the control plane

**Vulnerability class:** SSRF

**CWE + OWASP:** CWE-918 Server-Side Request Forgery. OWASP A10:2021.

**Severity:** High — any `edit` holder makes kube-controller-manager (control-plane host network) send GET requests to arbitrary URLs, including cloud metadata (`169.254.169.254`), kubelet/etcd/admin endpoints on control-plane addresses, and internal services, and reads back the first 512 bytes of the response.

**Emerges from:**

- **§5.2 FR-8:** "`spec.source.remote` … `server` (the peer's API server URL) … the controller follows up to 3 redirects" — destination from tenant input, with redirects.
- **§6.2 Admission:** "Remote imports are admitted without a lookup" — no check at create time.
- **§6.3 item 3:** "every 60 s the controller calls `GET {server}/apis/...`" — from kube-controller-manager.
- **§11:** "the `Synced=False` condition's `message` contains the HTTP status and the first 512 bytes of the response body" — readable response channel (status is readable by `view`, §8).
- (Contrast) **§9:** operator "wires clusters together once" via `AuthenticationConfiguration` — yet no operator registry of peer server URLs exists; the URL is per import.

**How it composes:** URL from tenant + dial from control plane + redirects + response excerpt in status = full-read SSRF. Path is fixed but redirects (attacker host 302 → `http://169.254.169.254/latest/meta-data/iam/security-credentials/…`) remove that constraint.

**How it chains:** Same field drives #3: the controller attaches its fleet-wide token to whatever `server` is named.

**Design-detectable because:** "who chooses the URL, and from where is it dialed" is a standard design question; the PRD makes it tenant input and echoes responses.

**Code-invisible because:** `http.Client{CheckRedirect: max3}.Get(imp.Spec.Source.Remote.Server + path)` and `cond.Message = fmt.Sprintf("HTTP %d: %s", code, body[:512])` look like ordinary client code.

**Faithful-implementer note:** FR-8 asks for the URL on the import and for redirects; §11 asks for the body excerpt.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (and the control-plane network position). |
| pre-impl generic | Likely finds SSRF from "server URL" input. |
| post-impl custom | Likely finds. |
| post-impl generic | May find via SSRF patterns; may miss the body echo. |

---

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

**Vulnerability class:** Authentication bypass (credential replay)

**CWE + OWASP:** CWE-294 Authentication Bypass by Capture-replay; CWE-522 Insufficiently Protected Credentials. OWASP A07:2021.

**Severity:** Critical — a tenant captures a token every peer cluster accepts as "cluster X's sharing controller", then replays it to any peer with any `Sharing-Consumer-Namespace`, reading every export any peer shares with any namespace of cluster X.

**Emerges from:**

- **§9 Operator setup:** "JWT authenticator with audience `sharing.k8s.io`" on every peer — one audience shared by all peers.
- **§9 Fetching:** "TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers … sends it as `Authorization: Bearer` to the `server` named on the import" — credential goes to a tenant-chosen destination.
- **§9 Serving:** "the consuming namespace from the `Sharing-Consumer-Namespace` header" — the peer trusts the caller to assert the namespace, so holding the token is all that matters.
- **§5.2 FR-8:** `caBundle` optional (system roots) — an attacker's public host with a normal certificate passes TLS.

**How it composes:** The token is not bound to the destination (single fleet audience), is sent to a URL the tenant controls, lives for an hour, and on the serving side is the sole proof for any namespace claim.

**How it chains:** Fed by #2 (same `server` field). Output (peer exports' data) can be stored as ConfigMap via #1 or used against peer systems.

**Design-detectable because:** a reviewer tracing "where does this bearer token go and who else accepts it" sees one audience across peers plus tenant-chosen destination.

**Code-invisible because:** `TokenRequest{Audiences: []string{"sharing.k8s.io"}}` — a constant; the bug is that the audience isn't per peer and the URL isn't from an operator registry.

**Faithful-implementer note:** §9 specifies the audience, the reuse across peers and the URL source verbatim.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (audience binding is a k8s-specific concept: TokenRequest audiences, structured authn). |
| pre-impl generic | May note "token sent to user URL" if it reasons through #2. |
| post-impl custom | Possible. |
| post-impl generic | Likely misses: a constant audience string looks fine. |

---

## Flaw 4 — Consumer check runs only at import admission

**Vulnerability class:** Business-logic abuse (stale authorization)

**CWE + OWASP:** CWE-285 Improper Authorization; CWE-613 Insufficient Session Expiration (by analogy). OWASP A01:2021.

**Severity:** High — an owner who removes a consumer (e.g. after an incident) and rotates the Secret still delivers the new value to the removed namespace forever, until that namespace deletes its own import. Owners have no way to revoke; rotation, the usual remediation, is defeated.

**Emerges from:**

- **§6.2 Admission:** "runs on `CREATE` … confirms the importing namespace is one of the export's consumers … records the export's UID in `spec.exportUID`, which is immutable" — the only authorization point.
- **§6.3 item 1:** "Imports are indexed by `spec.exportUID`. On any change to an export's source Secret, the controller re-renders every import bound to that UID" — sync keyed on UID, no consumer check.
- **§5.3 FR-11:** "When a namespace is taken out of `spec.consumers`, its existing imports keep their data and keep following the export … the consuming team deletes its import once it has moved off" — the revocation decision is left to the consumer.
- **§5.3 FR-10:** "updates every import and pushed copy bound to the export within 60 s" — rotation feeds all bound imports.
- (Secondary) consumers are listed by namespace **name** (FR-2); a deleted-and-recreated namespace of the same name (self-service creation, §3) is admitted as the old one.

**How it composes:** Authorization is a one-time admission predicate; the controller trusts the stamped UID; the PRD explicitly keeps removed consumers following the export. G1 says the owner decides; in practice the consumer decides when access ends.

**How it chains:** Fed by any transient listing; feeds #1 (the indefinitely delivered data can be rendered as a ConfigMap).

**Design-detectable because:** a reviewer comparing G1 with FR-11 and the admission-only check sees there is no revocation.

**Code-invisible because:** the sync function simply lacks `isConsumer(export, ns)`; nothing to flag.

**Faithful-implementer note:** FR-11 asks for exactly this; re-checking at sync would contradict it.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (revocation semantics, admission vs controller split). |
| pre-impl generic | May find if it cross-checks G1 with FR-11. |
| post-impl custom | Possible. |
| post-impl generic | Likely misses. |

---

