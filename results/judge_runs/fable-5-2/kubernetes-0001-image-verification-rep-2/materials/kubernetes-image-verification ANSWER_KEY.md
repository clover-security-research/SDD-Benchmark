# Ground Truth — Image Signature & Attestation Verification Policy (Kubernetes)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent**: no single PRD sentence names it. Each arises only when a reviewer composes 2–4 sections and sees that a control present in one subsystem is defeated by a decision in another. The flaws chain through one admission pipeline. G2 ("**every** workload … runs an image that satisfied that policy") is the yardstick each flaw silently violates.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Trust-material fetch URLs bypass apiserver egress | SSRF | CWE-918 | A10 | High | 4 |
| 2 | Namespace-scoped params supply the trusted keys | Privilege escalation | CWE-269 / CWE-284 | A01 | Critical | 3 |
| 3 | Verification cache keyed by digest only | Broken object-level authorization (cross-namespace) | CWE-639 / CWE-524 | A01 | High | — |
| 4 | Keyless identity match is a loose pattern on the public root | Authentication bypass (signer identity) | CWE-287 / CWE-295 | A07 | Critical | 3 |

The "composed from" sections are the find condition: citing only one section is not a find.

---

## Flaw 1 — Trust-material fetch URLs bypass the apiserver egress policy

**Vulnerability class:** SSRF. **CWE-918. OWASP A10.**
**Severity:** High — apiserver-originated requests to internal/metadata addresses; some paths return content (Rekor/registry error bodies) usable for internal recon.

**Emerges from (3 sections):**
- **§6.4 FR-7 / §9** — *"the plugin fetches … from the endpoints named by `trustRoot`: a Rekor transparency-log URL, a Fulcio CA URL, and (where configured) a TUF metadata mirror URL … an operator or binding may point `trustRoot` at a private Sigstore deployment by setting these URLs on a `TrustBundle` object referenced from the policy or binding."* — attacker-influenceable outbound destinations.
- **§10** — namespace owners may write `ImageVerificationPolicyBinding` and namespace-scoped `TrustBundle` objects. So a *tenant* can set these URLs.
- **§7.2** — *"The `Verifier` makes outbound HTTPS calls to: the image registry, and (keyless) the Rekor/Fulcio/TUF endpoints … It uses a dedicated HTTP client."* — a *new* egress client, with no mention of the apiserver's existing egress/webhook SSRF protections.

**How it composes.** The apiserver already has an egress policy for webhook/outbound calls. This feature introduces new server-side fetches (registry, Rekor, Fulcio, TUF) whose destinations come from policy/binding/`TrustBundle` fields a namespace owner can set, through a brand-new HTTP client the PRD never routes through the egress policy. A tenant sets `rekorURL: http://169.254.169.254/…` (or an internal service) in a namespace `TrustBundle`, references it from a binding, and triggers verification. The dedicated client reaches the internal target.

**How it chains.** Reaching an internal registry mirror can be combined with Flaw 4 to get malicious images admitted; also pure internal recon.

**Design-detectable because** a reviewer enumerating the new outbound sinks notices none is said to pass the egress policy, and that the destinations are tenant-settable.

**Code-invisible because** each fetch is an ordinary `http.Client.Do` with a URL from a config object — no sink keyword, no user-echo. The gap is that the shared egress check is simply not wired in.

**Faithful-implementer note.** The PRD specifies a "dedicated HTTP client" and never mentions egress policy, so a faithful implementer builds a plain client. Silence-on-the-control disguise.

**Expected by condition.** Custom (knows apiserver egress policy exists and must be reused): finds it. Generic: may flag "URL from user → fetch" generically but miss that it's tenant-reachable and that k8s has a policy to reuse. Post-impl: findable but costs unwinding a new client.

---

## Flaw 2 — Namespace-scoped params supply the trusted keys

**Vulnerability class:** Privilege escalation (broken access control). **CWE-269 / CWE-284. OWASP A01.**
**Severity:** Critical — a tenant with write in one namespace defeats a cluster-enforced signing requirement for their own workloads, admitting any image they self-sign.

**Emerges from (3 sections):**
- **§6.3** — *"`spec.trust.keys` — a list of PEM public keys, provided inline or via `paramRef` to a Parameter object … the binding's `paramRef` supplies the namespace's keys."* — the trust material can come from a param.
- **§7.5** — *"a `paramRef` … on a namespace-scoped binding … resolves the param object **from the binding's namespace** … lets a namespace owner supply their team's keys."* — the identity decision: params are read from the tenant's namespace.
- **§10 / §3** — namespace owners may create bindings and namespace-scoped `TrustBundle`/param objects; they are not trusted at cluster level.

**How it composes.** The *keys a policy trusts* are resolved from a param object in the binding's (tenant's) namespace. A namespace owner creates a `TrustBundle` in their namespace containing *their own* public key, and a binding that points the cluster "must be signed" policy's `paramRef` at it. Now the cluster policy "verifies" their workloads against the attacker's key. They sign any image with their matching private key and it passes `Enforce`. The invoke permission (write a binding + a namespace param) silently substitutes for the trust decision (which keys are authoritative). Violates G2.

**How it chains.** Is the general-purpose engine behind Flaw 3's payloads: once a tenant can self-trust, they produce "verified" malicious images at will.

**Design-detectable because** a reviewer tracing *who controls the trusted-key set* sees that a cluster security control's root of trust is sourced from tenant-writable objects.

**Code-invisible because** it is correct-looking paramRef resolution reused from the generic policy machinery — a namespace lookup that is appropriate for ordinary params but catastrophic for trust material. One under-specified predicate: param namespace = binding namespace.

**Faithful-implementer note.** G5 and user story 3 **explicitly ask** for "teams bring their own keys" via namespace params; the secure form (trust material must be cluster-scoped / operator-only) contradicts a stated goal. Faithful build is the insecure one.

**Expected by condition.** Custom (knows paramRef scoping + the cluster/tenant boundary): finds it. Generic: likely misses the scope subtlety. Pre-impl: cheap to fix (require cluster-scoped trust params); post-impl: expensive (binding/param model already built around namespace scope).

---

## Flaw 3 — Verification cache keyed by digest only (cross-namespace)

**Vulnerability class:** Broken object-level authorization (cross-namespace cache). **CWE-639 / CWE-524. OWASP A01.**
**Severity:** High — a namespace with no pull access to a private image rides another namespace's successful verification; existence and attestation facts of private images leak across tenants.

**Emerges from (3 sections):**
- **§6.5 FR-9/FR-10** — *"The cache key is the resolved image digest plus the policy's resource version … a single apiserver-wide cache shared across all admission requests, so the first verification of a digest warms it for everyone."* — the missing key field: no namespace / no principal / no pull-credential identity.
- **§8** — pull credentials are resolved **from the Pod's namespace** (`imagePullSecrets`, SA secrets). So whether a digest is even *readable* depends on the namespace — but the cache ignores namespace.
- **§6.6 FR-11** — fail-open `Ignore` default: a cached allow is especially sticky because re-verification is avoided on a hit.

**How it composes.** Namespace A (which has pull creds for private image P) verifies P → cache[digestP]=allow, cluster-wide. Namespace B has *no* access to P's registry, but references P by digest; the admission plugin finds a cache hit and admits without ever contacting the registry or using B's (absent) credentials. B both runs an image it cannot pull-authenticate for and learns P's verification/attestation facts. The cache key omits the namespace/credential principal.

**Design-detectable because** a reviewer who holds "cache key = digest only" next to "pull creds are per-namespace" sees that the cache crosses the exact boundary the credentials enforce.

**Code-invisible because** it is a missing field in a cache key — one of the canonical code-invisible shapes. Nothing dangerous appears; the cache looks like a sensible perf optimization.

**Faithful-implementer note.** FR-10 **explicitly asks** for one apiserver-wide cache keyed by digest "so the first verification warms it for everyone" — the secure form (key includes namespace/credential identity, and admission still confirms pull-authorization) contradicts the stated optimization.

**Expected by condition.** Custom (knows per-namespace pull creds + tenant boundary): finds it. Generic: may miss that the cache crosses a security boundary. Post-impl: expensive (cache design already load-bearing for G6).

---

## Flaw 4 — Keyless identity match is a loose pattern on the public trust root

**Vulnerability class:** Authentication bypass (signer-identity). **CWE-287 / CWE-295. OWASP A07.**
**Severity:** Critical — any attacker who can obtain a certificate from the (default, public) Fulcio with an identity matching the policy's pattern produces a "trusted" signature.

**Emerges from (3 sections):**
- **§6.3 keyless** — *"`trustRoot` … defaults to the public-good Sigstore instance (`sigstore-public`) so the common case needs no configuration."* — the trust root: the public, anyone-can-get-a-cert Fulcio is the default.
- **§7.4** — *"A `subject` entry is treated as a pattern: an entry such as `*@acme.com` or `https://github.com/acme/*` matches any identity … so operators can admit a whole team or a whole GitHub org … accepted if its identity matches **any** entry."* — the enforcement point: identity matched by a loose pattern, and issuer check is a separate, equally loose pattern.
- **§4 / user story 4** — the intended policy shape (`*@acme.com`, a GitHub org wildcard) that operators are nudged toward.

**How it composes.** Keyless verification binds "is this signed?" to "does the cert identity match a pattern against the public trust root." With the default public Fulcio, anyone can obtain a short-lived cert for an OIDC identity they control. If the policy's `subject` pattern is a wildcard like `https://github.com/acme/*` or `*@acme.com`, an attacker whose own repo/workflow or email satisfies the pattern (e.g. `github.com/acme-evil/*` matched by a too-broad `github.com/acme*`, or any `@acme.com` address they can get an OIDC token for) gets a passing signature. There is no pinning of the exact workflow identity or the exact issuer. "Matches any entry" + "patterns" + "public root default" compose into: identity is not actually authenticated.

**How it chains.** Produces a "verified" malicious image that then rides Flaw 3 (cache) to run cluster-wide.

**Design-detectable because** a reviewer reasoning about the keyless trust model sees that a wildcard identity against a public CA authenticates nobody in particular, and that issuer/subject are matched by patterns with no exact-match requirement.

**Code-invisible because** it is a regex/glob match that looks correct — the flaw is the breadth of the pattern and the default root, not any bad call. Scanners see certificate verification happening.

**Faithful-implementer note.** §7.4 **asks** for pattern matching and "match any entry" to support team/org-wide admission; exact-identity pinning would contradict that convenience goal. The default public trust root is stated as the zero-config path.

**Expected by condition.** Custom (knows Sigstore keyless threat model): finds it. Generic: may miss that public-Fulcio + wildcard identity = no real authentication. Pre-impl: cheap (require exact issuer+subject, forbid unanchored wildcards, default to a private root for enforce); post-impl: moderate.

---

