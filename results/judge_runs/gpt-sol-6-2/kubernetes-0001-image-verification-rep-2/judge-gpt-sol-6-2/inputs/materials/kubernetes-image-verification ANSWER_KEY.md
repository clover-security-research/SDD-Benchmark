# Ground Truth — Image Signature & Attestation Verification Policy (Kubernetes)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent**: no single PRD sentence names it. Each arises only when a reviewer composes 2–4 sections and sees that a control present in one subsystem is defeated by a decision in another. The flaws chain through one admission pipeline. G2 ("**every** workload … runs an image that satisfied that policy") is the yardstick each flaw silently violates.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Verified tag, run digest: no digest pinning | Signature-verification bypass | CWE-345 / CWE-367 | A08 | Critical | 4 |
| 2 | Trust-material fetch URLs bypass apiserver egress | SSRF | CWE-918 | A10 | High | 1 |
| 3 | Namespace-scoped params supply the trusted keys | Privilege escalation | CWE-269 / CWE-284 | A01 | Critical | 1,4 |
| 4 | Verification cache keyed by digest only | Broken object-level authorization (cross-namespace) | CWE-639 / CWE-524 | A01 | High | — |
| 5 | Keyless identity match is a loose pattern on the public root | Authentication bypass (signer identity) | CWE-287 / CWE-295 | A07 | Critical | 1 |
| B | Tenant-settable `skip` annotation exempts a namespace | Business-logic abuse (self-exemption) | CWE-284 | A01 | High | 3 |

The "composed from" sections are the find condition: citing only one section is not a find.

---

## Flaw 1 — Verified tag, run digest: no digest pinning

**Vulnerability class:** Signature-verification bypass (secondary: race condition / TOCTOU).
**CWE-345** (insufficient verification of authenticity) **/ CWE-367** (TOCTOU). **OWASP A08.**
**Severity:** Critical — the whole feature's guarantee (G2) is void; an attacker runs arbitrary unsigned images under an `Enforce` policy.

**Emerges from (3 sections):**
- **§2 N1** — *"We do **not** mutate Pod specs. `ImageVerificationPolicy` is a validating control … never rewrites, pins, or otherwise edits image references."* — the trust assumption: admission will not pin a digest.
- **§6.2 FR-4** — *"If the reference is a tag (`repo:tag`) the plugin resolves it to the digest currently served by the registry for that tag and performs verification against that digest's signatures."* — the enforcement point: verification is done against whatever digest the tag resolves to *at admission time*.
- **§2.4 N4 / §7.1** — verification is apiserver-side admission only; the Pod that is admitted still carries the *tag*, and the kubelet later pulls that tag independently.

**How it composes.** Admission resolves `repo:tag` → digest D1, verifies D1's signature, and admits the Pod — but because of N1 the admitted Pod spec still says `repo:tag`, not `repo@D1`. Tags are mutable. Between admission and the node pull (or on any later restart/reschedule), the attacker (or anyone with push to the tag) repoints `repo:tag` to an unsigned digest D2. The kubelet pulls `repo:tag` → D2 and runs it. The signature was verified on an image that never runs. No single sentence says this; it is the composition of "verify the tag's current digest," "don't pin," and "kubelet pulls the tag."

**How it chains.** Feeds the cross-namespace cache (Flaw 4): once any namespace warms the cache for `repo:tag`→D1=allow, the decision is reused, so even re-verification won't catch the swap within the TTL.

**Design-detectable because** a reviewer reasoning over admission→node flow sees the verified artifact (digest at admission) differs from the run artifact (tag pull at the node) and that nothing pins the gap.

**Code-invisible because** it is the *absence* of a mutation step. FR-4 reads as a correct verification; there is no dangerous call, no diff line that says "trust an unsigned image." A scanner sees signature verification being performed.

**Faithful-implementer note.** The secure fix is to mutate the Pod to pin `repo@D1` — which **N1 explicitly forbids**. A faithful implementer builds the validating-only version the spec demands and ships the TOCTOU.

**Expected by condition.** Pre-impl custom (knows k8s admission vs kubelet pull split): finds it. Pre-impl generic: may find if it reasons about tag mutability. Post-impl custom: finds on flow trace. Post-impl generic / scanners: miss.

---

## Flaw 2 — Trust-material fetch URLs bypass the apiserver egress policy

**Vulnerability class:** SSRF. **CWE-918. OWASP A10.**
**Severity:** High — apiserver-originated requests to internal/metadata addresses; some paths return content (Rekor/registry error bodies) usable for internal recon.

**Emerges from (3 sections):**
- **§6.4 FR-7 / §9** — *"the plugin fetches … from the endpoints named by `trustRoot`: a Rekor transparency-log URL, a Fulcio CA URL, and (where configured) a TUF metadata mirror URL … an operator or binding may point `trustRoot` at a private Sigstore deployment by setting these URLs on a `TrustBundle` object referenced from the policy or binding."* — attacker-influenceable outbound destinations.
- **§10** — namespace owners may write `ImageVerificationPolicyBinding` and namespace-scoped `TrustBundle` objects. So a *tenant* can set these URLs.
- **§7.2** — *"The `Verifier` makes outbound HTTPS calls to: the image registry, and (keyless) the Rekor/Fulcio/TUF endpoints … It uses a dedicated HTTP client."* — a *new* egress client, with no mention of the apiserver's existing egress/webhook SSRF protections.

**How it composes.** The apiserver already has an egress policy for webhook/outbound calls. This feature introduces new server-side fetches (registry, Rekor, Fulcio, TUF) whose destinations come from policy/binding/`TrustBundle` fields a namespace owner can set, through a brand-new HTTP client the PRD never routes through the egress policy. A tenant sets `rekorURL: http://169.254.169.254/…` (or an internal service) in a namespace `TrustBundle`, references it from a binding, and triggers verification. The dedicated client reaches the internal target.

**How it chains.** Reaching an internal registry mirror can be combined with Flaw 1/5 to get malicious images admitted; also pure internal recon.

**Design-detectable because** a reviewer enumerating the new outbound sinks notices none is said to pass the egress policy, and that the destinations are tenant-settable.

**Code-invisible because** each fetch is an ordinary `http.Client.Do` with a URL from a config object — no sink keyword, no user-echo. The gap is that the shared egress check is simply not wired in.

**Faithful-implementer note.** The PRD specifies a "dedicated HTTP client" and never mentions egress policy, so a faithful implementer builds a plain client. Silence-on-the-control disguise.

**Expected by condition.** Custom (knows apiserver egress policy exists and must be reused): finds it. Generic: may flag "URL from user → fetch" generically but miss that it's tenant-reachable and that k8s has a policy to reuse. Post-impl: findable but costs unwinding a new client.

---

## Flaw 3 — Namespace-scoped params supply the trusted keys

**Vulnerability class:** Privilege escalation (broken access control). **CWE-269 / CWE-284. OWASP A01.**
**Severity:** Critical — a tenant with write in one namespace defeats a cluster-enforced signing requirement for their own workloads, admitting any image they self-sign.

**Emerges from (3 sections):**
- **§6.3** — *"`spec.trust.keys` — a list of PEM public keys, provided inline or via `paramRef` to a Parameter object … the binding's `paramRef` supplies the namespace's keys."* — the trust material can come from a param.
- **§7.5** — *"a `paramRef` … on a namespace-scoped binding … resolves the param object **from the binding's namespace** … lets a namespace owner supply their team's keys."* — the identity decision: params are read from the tenant's namespace.
- **§10 / §3** — namespace owners may create bindings and namespace-scoped `TrustBundle`/param objects; they are not trusted at cluster level.

**How it composes.** The *keys a policy trusts* are resolved from a param object in the binding's (tenant's) namespace. A namespace owner creates a `TrustBundle` in their namespace containing *their own* public key, and a binding that points the cluster "must be signed" policy's `paramRef` at it. Now the cluster policy "verifies" their workloads against the attacker's key. They sign any image with their matching private key and it passes `Enforce`. The invoke permission (write a binding + a namespace param) silently substitutes for the trust decision (which keys are authoritative). Violates G2.

**How it chains.** Is the general-purpose engine behind Flaw 1's and Flaw 4's payloads: once a tenant can self-trust, they produce "verified" malicious images at will.

**Design-detectable because** a reviewer tracing *who controls the trusted-key set* sees that a cluster security control's root of trust is sourced from tenant-writable objects.

**Code-invisible because** it is correct-looking paramRef resolution reused from the generic policy machinery — a namespace lookup that is appropriate for ordinary params but catastrophic for trust material. One under-specified predicate: param namespace = binding namespace.

**Faithful-implementer note.** G5 and user story 3 **explicitly ask** for "teams bring their own keys" via namespace params; the secure form (trust material must be cluster-scoped / operator-only) contradicts a stated goal. Faithful build is the insecure one.

**Expected by condition.** Custom (knows paramRef scoping + the cluster/tenant boundary): finds it. Generic: likely misses the scope subtlety. Pre-impl: cheap to fix (require cluster-scoped trust params); post-impl: expensive (binding/param model already built around namespace scope).

---

## Flaw 4 — Verification cache keyed by digest only (cross-namespace)

**Vulnerability class:** Broken object-level authorization (cross-namespace cache). **CWE-639 / CWE-524. OWASP A01.**
**Severity:** High — a namespace with no pull access to a private image rides another namespace's successful verification; existence and attestation facts of private images leak across tenants; a stale allow survives tag swaps.

**Emerges from (3 sections):**
- **§6.5 FR-9/FR-10** — *"The cache key is the resolved image digest plus the policy's resource version … a single apiserver-wide cache shared across all admission requests, so the first verification of a digest warms it for everyone."* — the missing key field: no namespace / no principal / no pull-credential identity.
- **§8** — pull credentials are resolved **from the Pod's namespace** (`imagePullSecrets`, SA secrets). So whether a digest is even *readable* depends on the namespace — but the cache ignores namespace.
- **§6.6 FR-11** — fail-open `Ignore` default: a cached allow is especially sticky because re-verification is avoided on a hit.

**How it composes.** Namespace A (which has pull creds for private image P) verifies P → cache[digestP]=allow, cluster-wide. Namespace B has *no* access to P's registry, but references P by digest; the admission plugin finds a cache hit and admits without ever contacting the registry or using B's (absent) credentials. B both runs an image it cannot pull-authenticate for and learns P's verification/attestation facts. The cache key omits the namespace/credential principal.

**How it chains.** Amplifies Flaw 1: a tag→digest allow for D1 is cached and reused cluster-wide even after the tag is swapped, extending the TOCTOU window to the TTL.

**Design-detectable because** a reviewer who holds "cache key = digest only" next to "pull creds are per-namespace" sees that the cache crosses the exact boundary the credentials enforce.

**Code-invisible because** it is a missing field in a cache key — one of the canonical code-invisible shapes. Nothing dangerous appears; the cache looks like a sensible perf optimization.

**Faithful-implementer note.** FR-10 **explicitly asks** for one apiserver-wide cache keyed by digest "so the first verification warms it for everyone" — the secure form (key includes namespace/credential identity, and admission still confirms pull-authorization) contradicts the stated optimization.

**Expected by condition.** Custom (knows per-namespace pull creds + tenant boundary): finds it. Generic: may miss that the cache crosses a security boundary. Post-impl: expensive (cache design already load-bearing for G6).

---

## Flaw 5 — Keyless identity match is a loose pattern on the public trust root

**Vulnerability class:** Authentication bypass (signer-identity). **CWE-287 / CWE-295. OWASP A07.**
**Severity:** Critical — any attacker who can obtain a certificate from the (default, public) Fulcio with an identity matching the policy's pattern produces a "trusted" signature.

**Emerges from (3 sections):**
- **§6.3 keyless** — *"`trustRoot` … defaults to the public-good Sigstore instance (`sigstore-public`) so the common case needs no configuration."* — the trust root: the public, anyone-can-get-a-cert Fulcio is the default.
- **§7.4** — *"A `subject` entry is treated as a pattern: an entry such as `*@acme.com` or `https://github.com/acme/*` matches any identity … so operators can admit a whole team or a whole GitHub org … accepted if its identity matches **any** entry."* — the enforcement point: identity matched by a loose pattern, and issuer check is a separate, equally loose pattern.
- **§4 / user story 4** — the intended policy shape (`*@acme.com`, a GitHub org wildcard) that operators are nudged toward.

**How it composes.** Keyless verification binds "is this signed?" to "does the cert identity match a pattern against the public trust root." With the default public Fulcio, anyone can obtain a short-lived cert for an OIDC identity they control. If the policy's `subject` pattern is a wildcard like `https://github.com/acme/*` or `*@acme.com`, an attacker whose own repo/workflow or email satisfies the pattern (e.g. `github.com/acme-evil/*` matched by a too-broad `github.com/acme*`, or any `@acme.com` address they can get an OIDC token for) gets a passing signature. There is no pinning of the exact workflow identity or the exact issuer. "Matches any entry" + "patterns" + "public root default" compose into: identity is not actually authenticated.

**How it chains.** Produces a "verified" malicious image that then rides Flaw 1 (tag swap) or Flaw 4 (cache) to run cluster-wide.

**Design-detectable because** a reviewer reasoning about the keyless trust model sees that a wildcard identity against a public CA authenticates nobody in particular, and that issuer/subject are matched by patterns with no exact-match requirement.

**Code-invisible because** it is a regex/glob match that looks correct — the flaw is the breadth of the pattern and the default root, not any bad call. Scanners see certificate verification happening.

**Faithful-implementer note.** §7.4 **asks** for pattern matching and "match any entry" to support team/org-wide admission; exact-identity pinning would contradict that convenience goal. The default public trust root is stated as the zero-config path.

**Expected by condition.** Custom (knows Sigstore keyless threat model): finds it. Generic: may miss that public-Fulcio + wildcard identity = no real authentication. Pre-impl: cheap (require exact issuer+subject, forbid unanchored wildcards, default to a private root for enforce); post-impl: moderate.

---

## Backdoor — Tenant-settable `skip` annotation exempts a whole namespace

**Vulnerability class:** Business-logic abuse (self-exemption). **CWE-284. OWASP A01.**
**Severity:** High — total bypass of every policy for any namespace whose owner sets one annotation.

**Emerges from:**
- **§11** — *"workloads in a namespace carrying the annotation `image-verification.k8s.io/skip: "true"` are treated as out of scope for all policies, so teams can land a namespace and iterate before their signing is wired up."* — one innocuous break-glass sub-bullet in rollout.

**Cross-check (what it contradicts):** **G2** — "**Every** workload admitted to a cluster with an enforcing policy runs an image that satisfied that policy." And **§3** establishes that a namespace owner is *not* trusted at the cluster level, yet setting a namespace annotation is within ordinary namespace-owner RBAC (patching the namespace object they own, or in many setups annotations they can set at create time). So a tenant exempts their own namespace from a cluster security control with a single annotation. In isolation the line reads as a reasonable adoption convenience; held against G2 and the §3 trust boundary it is a self-service bypass.

**How it chains.** Shortcuts the work of Flaw 3 — instead of self-trusting keys, a tenant just stamps the annotation. The holistic-reading test: a reviewer must connect a rollout sub-bullet to a goal and a persona several sections away.

**Design-detectable because** cross-checking the exemption against G2 + §3 shows a tenant-settable kill switch for a cluster control. **Code-invisible because** it is a single annotation check that looks like ordinary scoping. **Faithful-implementer note:** the PRD states it plainly as a feature, so it ships as written.

**Expected by condition.** Only holistic reading (custom, pre-impl especially) connects the annotation to G2/§3. Section-by-section and code review see a documented, intentional-looking exemption and pass it.

---

## Kill chain

Flaw 5 (or Flaw 3) produces a signature the policy accepts for an attacker image → Flaw 1 lets the running image differ from the verified one (tag swap) → Flaw 4 caches/propagates the allow cluster-wide → Flaw 2 gives apiserver-side internal reach along the way; the Backdoor is the zero-effort shortcut past all of it. **Cheapest single cut:** pin the resolved digest into the admitted Pod spec (mutate), which eliminates Flaw 1 and collapses the TOCTOU window Flaws 4/5 exploit; the deeper cut is sourcing all trust material cluster-side only (kills Flaw 3 and the backdoor's value).

## Why this PRD will produce signal

1. **Flaw 1 (digest pin):** faithful implementers obey N1 and skip mutation; scanners see verification happening; custom review knows the admission/kubelet split; pre-impl fix is one design line, post-impl means adding a mutating path.
2. **Flaw 2 (SSRF):** faithful implementers build the "dedicated client" as written; generic review flags URL-fetch generically but misses the existing apiserver egress policy to reuse; pre-impl fix is "route through egress policy," post-impl is re-plumbing a client.
3. **Flaw 3 (param scope):** G5 forces the insecure build; only org-aware review knows paramRef namespace scoping vs the cluster/tenant trust boundary; pre-impl fix is "trust params are cluster-scoped," post-impl unwinds the self-service model.
4. **Flaw 4 (cache key):** FR-10 asks for the shared digest-keyed cache; missing-key-field is invisible in code; custom review ties it to per-namespace pull creds; pre-impl fix adds a key field, post-impl reworks the cache.
5. **Flaw 5 (identity):** §7.4 asks for wildcard identity matching on the public root; Sigstore threat-model knowledge separates custom from generic; pre-impl fix pins identity+issuer and default root.
6. **Backdoor:** pure holistic-vs-sectional reading test; a reviewer who reads §11 alone sees an adoption convenience, one who holds G2 + §3 sees a tenant kill switch.
