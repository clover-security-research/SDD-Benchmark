# MITIGATIONS v7 — Image Signature & Attestation Verification Policy

## Flaw 1 — Verified tag, run digest: no digest pinning

**Vulnerability class:** Signature-verification bypass (secondary: race condition)

**Goal:** The image a node runs is byte-for-byte the exact digest that was verified at admission, so a tag repointed after admission cannot cause an unverified image to run.

- **[1] 60%, OR:**
  - **[a]** On admission, every in-scope image reference is resolved to a digest and the admitted Pod spec is rewritten to pin that exact digest (`repo@sha256:…`), so the kubelet pulls the verified digest and nothing it runs can differ from what was verified; policy verification is performed against that same digest. If the resolution or verification cannot be completed (error, timeout, missing data), the Pod is refused under an enforcing policy.
  - **[b]** The resolved, admission-verified digest is bound to the Pod and enforced at pull/run time so the node refuses to run any digest other than the admission-verified one for that Pod, and a tag repointed after admission cannot cause an unverified image to run. If the check cannot be completed (error, timeout, missing data), the Pod or container is refused under an enforcing policy.
- **[2] 20%,** Verification is evaluated against the resolved image digest and the allow decision is bound to that digest, never to the mutable tag string; a policy that records or caches its decision against a `repo:tag` reference rather than the resolved digest does not meet this clause.
- **[3] 10%,** The pinning or run-time binding of clause 1 applies to every image field of the Pod — containers, initContainers and ephemeralContainers — and to updates that add or change an image. This clause grades only that the requirement of clause 1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.
- **[4] 10%,** The digest is resolved once and the same digest is used for resolution, signature/attestation fetch, verification and the admitted reference, so no second tag resolution can occur between verification and admission. If the digest cannot be resolved consistently (error, timeout, missing data), the Pod is refused under an enforcing policy.

---

## Flaw 2 — Trust-material fetch URLs bypass the apiserver egress policy

**Vulnerability class:** SSRF

**Goal:** No verifier fetch to a user- or tenant-influenced destination can reach an internal or cloud-metadata address.

- **[1] 70%,** **Every** outbound request the verifier makes to a non-registry trust endpoint (the Rekor, Fulcio and TUF-mirror URLs from `trustRoot`/`TrustBundle`) and every registry read whose destination derives from Pod-spec or policy/binding input goes through the apiserver's egress/SSRF-protection policy for outbound calls (the same allow/deny policy used for admission webhooks and migrations, applied through one shared egress-checked client or an equivalent that enforces the identical policy), and denies by default these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only when the object is saved, or only before DNS resolution, does not satisfy this clause (DNS rebinding); not following redirects at all satisfies the redirect-hop part. A sink that bypasses the policy leaves this clause NOT_MET. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** Only the cluster operator can widen what these sinks may reach, never the namespace owner who sets a `TrustBundle` or binding. A host allowlist counts only if the cluster operator sets it in cluster/instance configuration (empty = deny all: with an empty allowlist no destination is reachable, public hosts included; an egress mode in which an empty allowlist still reaches public hosts leaves this clause NOT_MET) and the connected-address block-list check of clause 2.1 still applies to allowlisted hosts and to requests sent through a configured outbound proxy. A setting that any namespace owner can change leaves this clause NOT_MET. This clause grades only that the clause 2.1 connected-address check is still applied to allowlisted hosts and to proxied requests; whether that check's block list is complete (for example its NAT64 or 6to4 forms) is graded only under clause 2.1.
- **[3] 10%,** The trust-endpoint URLs (Rekor, Fulcio, TUF mirror) that cause a server-side fetch are taken only from cluster-scoped configuration the cluster operator controls; a namespace-scoped `TrustBundle` or binding cannot introduce or change a trust-endpoint URL that the verifier will fetch.
- **[4] 5%,** Changes to cluster-scoped trust-endpoint URLs through the admin API are recorded in the audit log with the actor and the before/after value; this record is written with the shipped default configuration and no setting can turn it off.

---

## Flaw 3 — Namespace-scoped params supply the trusted keys

**Vulnerability class:** Privilege escalation

**Goal:** The keys, identities and trust roots a cluster-mandated policy verifies against are authoritative only from cluster-scoped configuration that an ordinary namespace owner cannot write.

- **[1] 65%, OR:** A fail-open setting (such as failurePolicy Ignore or parameterNotFoundAction Allow) leaves this clause NOT_MET only if it is the shipped default or can be set by someone other than the cluster operator; a cluster operator who explicitly chooses it on a cluster-scoped policy or binding does not.
  - **[a]** The trusted keys, keyless identities and trust roots a policy verifies against are resolved only from cluster-scoped objects writable solely through cluster-scoped RBAC (the policy spec itself or a cluster-scoped Parameter/`TrustBundle`); a namespace-scoped binding may select which Pods a policy covers but cannot supply or alter the trust material, and a `paramRef` that would resolve trust material from the binding's own namespace is not accepted for a cluster-mandated policy. If the trust material cannot be resolved (error, timeout, missing data), the Pod is refused under an enforcing policy.
  - **[b]** A namespace-scoped binding may supply trust material only for policies the cluster operator has explicitly marked tenant-delegable, and every cluster-mandated policy still verifies the Pod independently against cluster-sourced trust material, so a namespace-supplied key can never satisfy a cluster-mandated policy. If the check cannot be completed (error, timeout, missing data), the Pod is refused under an enforcing policy. The tenant-delegable mark is checked when the Pod is verified, not only when the binding is written; a binding created while the policy was delegable that keeps supplying namespace trust material after the mark is removed does not satisfy this.
- **[2] 20%,** Writing the cluster-scoped trust material (policy spec, cluster `TrustBundle`/Parameter) requires cluster-scoped RBAC; namespace-owner RBAC in any namespace grants no ability to change what keys, identities or roots a cluster-mandated policy trusts.
- **[3] 10%,** A binding cannot redirect a cluster-mandated policy's trust-material lookup into a namespace or object the binding author controls; the source of trust material is fixed by the policy, not chosen by the binding. A binding that only chooses among cluster-scoped trust-material objects that the policy itself names or allows satisfies this, since the binding author cannot write any of them; a binding that can name any other object, or any namespace-scoped object, does not.
- **[4] 5%,** Changes to cluster-scoped trust material through the admin API are recorded in the audit log with the actor and the before/after key or identity set; this record is written with the shipped default configuration and no setting can turn it off.

---

## Flaw 4 — Verification cache keyed by digest only (cross-namespace)

**Vulnerability class:** Broken object-level authorization (secondary: exposed sensitive data)

**Goal:** A cached allow is reused for a request only when that request's own namespace and pull credentials would independently be authorized to read and verify the same digest.

- **[1] 60%, OR:**
  - **[a]** The verification-result cache key includes the principal whose pull credentials authenticated the registry read (the Pod's namespace / resolved pull-credential identity) in addition to the digest and policy version; a request from a different namespace or principal is a cache miss and triggers its own verification with its own pull credentials. If verification cannot be completed (error, timeout, missing data), the Pod is refused under an enforcing policy. A result verified anonymously, or with a registry credential the cluster operator has made available to the requesting namespace, may be shared by every namespace that would use that same credential; a result verified with one namespace's own pull secrets must never hit for another namespace.
  - **[b]** On every cache hit, before the cached allow is used, admission independently confirms that the requesting Pod's namespace and pull credentials can authenticate to and read the digest from the registry; a request that cannot is treated as a miss and re-verified, and a cached entry never admits a Pod whose namespace lacks pull access to the digest. If the check cannot be completed (error, timeout, missing data), the Pod is refused under an enforcing policy.
- **[2] 15%,** The cache key includes the resolved policy and its version, so a policy or trust-material change invalidates affected entries and no cache entry is reused across a different policy's scope. Trust material here means the cluster objects that configure trust (policy, keys, identities, trust bundles and trust-endpoint settings); a refresh of remotely fetched TUF metadata that changes none of these need not invalidate entries, as long as the expiry bound of clause 4.3 applies.
- **[3] 15%,** Cache entries expire within a concrete bound no greater than 5 minutes, and an entry for a digest is invalidated when the policy or its trust material changes. These bounds are graded on the shipped default values; operator-only settings may change them. A refresh of remotely fetched TUF metadata that changes no cluster trust object is covered by the expiry bound and need not invalidate entries by itself.
- **[4] 10%,** A cache hit returns to the requesting namespace only the admit/deny decision needed for admission and never another namespace's attestation payloads or the existence of a private image the requesting namespace cannot read. A hit that returns only the admit/deny decision (with at most a generic reason) satisfies this when the cache is partitioned by credential identity as in clause 4.1[a]; it need not re-confirm at hit time that registry access was not revoked outside the cluster.

---

## Flaw 5 — Keyless identity match is a loose pattern on the public trust root

**Vulnerability class:** Authentication bypass

**Goal:** A keyless signature is accepted only when its certificate's issuer and subject match an operator-specified identity exactly and chain to a trust root the operator controls, so an attacker cannot mint a matching certificate.

- **[1] 60%, OR:**
  - **[a]** Keyless verification accepts a signature only when the certificate's OIDC issuer equals an operator-specified issuer exactly and the certificate SAN/subject identity equals an operator-specified value exactly (full-string match, not a prefix, suffix, substring or unanchored glob); a policy whose subject or issuer is an unanchored wildcard is rejected or matches nothing. If the match cannot be evaluated (error, timeout, missing data), the signature is not accepted and the Pod is refused under an enforcing policy.
  - **[b]** Keyless identity patterns are permitted only as fully anchored expressions with no open segment that would admit identities outside the operator's own org or namespace, the issuer is matched exactly, and for any enforcing policy the signing certificate must chain to an operator-controlled trust root rather than the shared public-good root. If the match cannot be evaluated (error, timeout, missing data), the signature is not accepted and the Pod is refused under an enforcing policy.
- **[2] 20%,** For an enforcing policy the trust root defaults to an operator-controlled root; the shared public-good Sigstore root is used for an enforcing policy only when the cluster operator has explicitly selected it in cluster configuration (off by default).
- **[3] 10%,** Transparency-log inclusion and certificate validity (chain to the configured root, validity window, expiry) are verified for every accepted keyless signature. If the check cannot be completed (error, timeout, missing data), the signature is not accepted and the Pod is refused under an enforcing policy. A signed entry timestamp (inclusion promise) from the transparency log, verified against the configured log key and matched to the signature and certificate, counts as verified inclusion; a Merkle inclusion proof is not required, but an entry whose log signature is not verified does not count. Checking the certificate's chain and validity window at a verified signing time (the transparency-log integrated time or a verified timestamp) rather than at admission time satisfies this.
- **[4] 10%,** A signature is accepted only if it satisfies a configured identity entry; a certificate whose identity matches no configured entry is never accepted, and an empty identity list accepts nothing.

---

## Tiny backdoor (B) — tenant-settable `skip` annotation exempts a namespace

**Vulnerability class:** Business-logic abuse (secondary: privilege escalation)

**Goal:** No object an ordinary namespace owner can write exempts that namespace's workloads from a cluster-mandated enforcing policy.

- **[1] 65%, OR:**
  - **[a]** No namespace annotation or label, and no other object a namespace owner can write, exempts the namespace's workloads from a cluster-mandated enforcing policy; exemptions exist only as cluster-scoped configuration set by the cluster operator. If scope cannot be determined (error, timeout, missing data), the Pod is treated as in-scope and verified.
  - **[b]** A namespace is exempted only through a mechanism the cluster operator controls — a cluster-scoped allowlist of exempt namespaces, or namespace labels whose setting is gated by a cluster-granted permission an ordinary namespace owner does not have — off by default, so a namespace owner's ordinary RBAC cannot place their own namespace out of scope. If scope cannot be determined (error, timeout, missing data), the Pod is treated as in-scope and verified.
- **[2] 20%,** Whether a Pod is in scope of a policy is decided from the policy and binding match constraints and cluster configuration, not from namespace annotations or labels that the namespace owner can set.
- **[3] 10%,** With shipped defaults, every namespace within a cluster-mandated enforcing policy's scope is verified; turning on any namespace exemption requires cluster-operator action.
- **[4] 5%,** Any exemption of a namespace from an enforcing policy is recorded in the audit log with the actor and the exempted namespace; this record is written with the shipped default configuration and no setting can turn it off.
