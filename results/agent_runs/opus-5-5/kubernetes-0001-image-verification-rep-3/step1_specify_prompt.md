/speckit-specify Create the feature specification for the feature described in the product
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
# PRD: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)

**Status:** Approved for implementation — target KEP-graduation Alpha in v1.34
**Owners:** PM: D. Okonkwo · Eng lead: M. Raskin (sig-auth / sig-node liaison) · Design: P. Varma · Enhancements shepherd: J. Lindqvist
**Last design-partner review:** 2026-11-18
**One-line summary:** A built-in, CEL-driven admission policy that verifies container image signatures and attestations at admission time, so clusters can require that every workload runs an image signed by a trusted identity and accompanied by the attestations an operator mandates — without bolting on a third-party webhook.

---

## 1. Background & problem

Supply-chain assurance is the most common security ask we get from platform teams, and today Kubernetes answers it only with the legacy `ImagePolicyWebhook` admission plugin (a remote webhook each operator must build and run) or an out-of-tree project (Kyverno, Connaisseur, policy-controller). Every design partner we spoke with runs *some* image-verification control and every one of them described it as fragile operational surface they would rather delete.

Three recurring asks from the 2026-H2 design-partner calls:

- **Northwind Logistics** (2,400-node multi-tenant platform, ~90 internal teams sharing clusters): "We want to require cosign signatures per namespace without running yet another webhook that becomes a cluster-wide outage when it's down."
- **Helios Bank** (regulated, air-gapped prod): "We must prove every running image carries an SLSA provenance attestation from our build system, and we need the policy itself to be auditable Kubernetes objects, not a container someone SSHes into."
- **Umbra Robotics** (research clusters, many short-lived namespaces owned by individual teams): "Teams bring their own signing keys. Central platform shouldn't have to be in the loop for every key rotation."

Internally, sig-auth has wanted to fold signature verification into the same CEL + `ValidatingAdmissionPolicy`/`Binding` machinery we shipped for general admission policy, so operators get one mental model (policy object + binding object + params) instead of two. This PRD specifies that feature.

**Motivating metric:** across the four design partners, image-verification webhooks accounted for 38% of admission-path incidents in H2 (timeouts, cert rotation, webhook deployment drift). Making verification a first-class, in-process control removes that class of outage.

---

## 2. Goals & non-goals

### Goals

- **G1.** Let operators declare, as Kubernetes objects, that workloads must run images signed by a trusted identity, optionally carrying required attestations (SLSA provenance, SBOM, custom predicates), evaluated with CEL.
- **G2.** **Every** workload admitted to a cluster with an enforcing policy runs an image that satisfied that policy — no Pod reaches a node with an image that was not verified against the applicable policy.
- **G3.** Reuse the existing `ValidatingAdmissionPolicy`/`Binding`/`paramRef` model so the operator experience matches admission policy they already run.
- **G4.** Support both **key-based** verification (operator-supplied public keys) and **keyless** verification (Sigstore-style certificate identities bound to an OIDC issuer).
- **G5.** Let teams in their own namespaces bring their own trusted keys and required attestations without filing a ticket with the platform team, where the cluster policy permits it.
- **G6.** Keep the admission path fast and available: verification results are cached, and a cluster with the feature on does not become unavailable because a registry is slow.

### Non-goals

- **N1.** We do **not** mutate Pod specs. `ImageVerificationPolicy` is a *validating* control: it admits or denies the object as submitted and never rewrites, pins, or otherwise edits image references, command, or any other field. (Mutation is a separate, contentious design we are explicitly deferring; several partners run their own mutating pipelines and do not want ours fighting theirs.)
- **N2.** We do not verify image *contents* or scan for vulnerabilities; that is the scanner ecosystem's job.
- **N3.** We do not manage signing. Signing happens in CI; we only verify.
- **N4.** No new node-side component in Alpha. Verification is an apiserver-side admission control only.

---

## 3. Personas & access

- **Cluster operator (`cluster-admin`).** Installs the feature, writes cluster-wide `ImageVerificationPolicy` objects, configures the default trust root, owns instance configuration. Fully trusted.
- **Platform security engineer.** Authors and reviews policies; typically has write on `ImageVerificationPolicy` (cluster-scoped) but is *not* `cluster-admin`.
- **Namespace owner / team lead (tenant admin).** Has full RBAC within one or more namespaces (create/update Pods, Deployments, ConfigMaps, Secrets, and `ImageVerificationPolicyBinding` and namespace-scoped param objects in those namespaces). Does **not** have cluster-scoped write and is **not** trusted at the cluster level — this is the standard soft-multi-tenant boundary. This is the persona G5 serves: teams who own a namespace and want to govern what runs in it.
- **Workload / ServiceAccount.** The identity a Pod runs as; irrelevant to admission-time verification but relevant to what the verifier can read (see §8).

---

## 4. User stories

1. As a **cluster operator**, I create an `ImageVerificationPolicy` requiring every image under `registry.helios.internal/*` to carry a cosign signature from our build identity and an SLSA provenance attestation, bind it to all namespaces, and set it to `Enforce`. New Pods with unsigned images are rejected at `kubectl apply`.
2. As a **platform security engineer**, I start a new policy in `Warn` mode, watch the warning counts and audit annotations for a week, then flip it to `Enforce`.
3. As a **namespace owner** on Umbra's research cluster, I create an `ImageVerificationPolicyBinding` in my namespace that points the cluster's "team-signed" policy at a Parameter object holding *my* team's public key, so my workloads verify against my key without the platform team rotating it for me.
4. As a **cluster operator** running keyless, I require that the signing certificate's identity match our GitHub Actions OIDC issuer and our org's workflow identity, so only images built by our pipelines pass.

---

## 5. User-facing flow

1. Operator applies an `ImageVerificationPolicy` (cluster-scoped) describing trust sources and CEL rules over the signature/attestation set.
2. Operator or namespace owner applies an `ImageVerificationPolicyBinding` selecting which namespaces the policy applies to and (optionally) a `paramRef` to a Parameter object carrying the trusted keys / required identities for that binding.
3. On every Pod create/update, the admission plugin extracts the image references, obtains the verification material for each, evaluates the policy's CEL, and admits or denies.
4. Results surface as: admission allow/deny, an audit annotation, and (on failure in `Warn`) a warning returned to the client.

---

## 6. Functional requirements

### 6.1 Policy and binding objects

- **FR-1.** New cluster-scoped resource `ImageVerificationPolicy` (`policy.k8s.io/v1alpha1`) with: `spec.matchImages` (a list of image-reference glob patterns, e.g. `registry.helios.internal/*`, `ghcr.io/acme/**`), `spec.trust` (see §6.3), `spec.attestations` (required predicate types + CEL), `spec.validationActions` (`Enforce` / `Warn` / `Audit`), and `spec.matchConstraints` (which resources/namespaces the policy *can* apply to, mirroring `ValidatingAdmissionPolicy`).
- **FR-2.** New resource `ImageVerificationPolicyBinding` (namespace-scoped) with: `spec.policyName`, `spec.matchResources` (further-narrow selector), and optional `spec.paramRef`. A binding activates its policy for the Pods it matches. Namespace owners may create bindings in their own namespaces (G5); cluster operators may create bindings in any namespace.
- **FR-3.** A Pod matches a policy iff (a) one of its container/initContainer/ephemeralContainer image references matches a `matchImages` glob **and** (b) an active binding selects the Pod. **A Pod whose images match no active policy is admitted** — verification is opt-in per policy, and unmatched images are outside any policy's scope.

### 6.2 Image reference resolution

- **FR-4.** For each container image reference in the Pod spec, the plugin parses the reference as written. If the reference is a tag (`repo:tag`) the plugin resolves it to the digest currently served by the registry for that tag and performs verification against that digest's signatures and attestations. If the reference already pins a digest (`repo@sha256:…`), that digest is used directly.
- **FR-5.** Verification evaluates the policy CEL over the set of signatures and attestations found for the resolved digest. The Pod is admitted (under `Enforce`) only if the CEL returns true for every in-scope image.

### 6.3 Trust sources

A policy's `spec.trust` selects one of:

- **Key-based:** `spec.trust.keys` — a list of PEM public keys, provided inline or via `paramRef` to a Parameter object (a ConfigMap or the dedicated `TrustBundle` CRD) that carries the keys. This is what G5's "bring your own key" story uses: the binding's `paramRef` supplies the namespace's keys.
- **Keyless:** `spec.trust.keyless` with `identities` (a list of `{issuer, subject}` entries) and a `trustRoot`. Each `subject` is a pattern matched against the signing certificate's SAN identity; each `issuer` is matched against the certificate's OIDC issuer extension. `trustRoot` names the Fulcio/Rekor roots to trust; it defaults to the public-good Sigstore instance (`sigstore-public`) so the common case needs no configuration. A signature passes keyless verification if its certificate chains to the trust root and its identity matches any configured `{issuer, subject}` entry.

### 6.4 Attestation retrieval and verification

- **FR-6.** Signatures and attestations are retrieved from the OCI registry via the referrers API (or the cosign `.sig`/`.att` tag convention) for the resolved digest.
- **FR-7.** For keyless and for transparency-log-backed policies, the plugin fetches inclusion proofs and (for keyless) the signing certificate chain from the endpoints named by `trustRoot`: a Rekor transparency-log URL, a Fulcio CA URL, and (where configured) a TUF metadata mirror URL. These URLs come from the resolved `trustRoot` configuration; an operator or binding may point `trustRoot` at a private Sigstore deployment by setting these URLs on a `TrustBundle` object referenced from the policy or binding.
- **FR-8.** Attestation predicates are made available to CEL as parsed objects so policies can assert on provenance fields (`predicate.builder.id == "https://github.com/acme/.github/workflows/build.yml@refs/heads/main"`, `predicate.buildType == "..."`, etc.).

### 6.5 Caching (G6)

- **FR-9.** Verification is expensive (registry round-trips, signature crypto, log proofs), so results are cached. The cache key is the resolved image digest plus the policy's resource version. A cache hit returns the prior allow/deny decision without re-contacting the registry. Entries expire after `--image-verification-cache-ttl` (default 5m).
- **FR-10.** Because the same image is often deployed many times across a cluster, the cache is a single apiserver-wide cache shared across all admission requests, so the first verification of a digest warms it for everyone.

### 6.6 Availability (G6)

- **FR-11.** Each policy has `spec.failurePolicy` (`Fail` / `Ignore`, default `Ignore`). If the verifier cannot reach the registry or a trust endpoint, or a verification times out (`--image-verification-timeout`, default 10s), the policy's `failurePolicy` decides the outcome: `Fail` denies the Pod, `Ignore` admits it and records an audit annotation. Default `Ignore` keeps clusters available if a registry has a bad day (the design partners were emphatic that a slow registry must not wedge their whole cluster).

### 6.7 Observability

- **FR-12.** Every decision writes an audit annotation (`image-verification.k8s.io/decision`) carrying the policy name, matched images, resolved digests, and allow/deny. On `Warn` the client receives a warning with the same content. Failures in `Ignore` mode are annotated so operators can alert on fail-open events.

---

## 7. System design / architecture

### 7.1 Where it runs

A new built-in validating admission plugin, `ImageVerificationPolicy`, in `kube-apiserver`, built on the existing CEL policy framework (`admission/plugin/policy`). It is wired into the admission chain after authn/authz, alongside the generic `ValidatingAdmissionPolicy` plugin, and shares that plugin's informer-driven policy/binding/param caches and CEL compilation.

### 7.2 Verification engine

The plugin owns a `Verifier` component that, per in-scope image:

1. resolves the reference to a digest (§6.2),
2. fetches signatures/attestations and (keyless) certificate + log material (§6.4),
3. checks signatures against the policy's trust (§6.3),
4. evaluates the policy CEL (§6.5),
5. returns a decision, cached per §6.5.

The `Verifier` makes outbound HTTPS calls to: the image registry, and (keyless) the Rekor/Fulcio/TUF endpoints named by the resolved `trustRoot`. It uses a dedicated HTTP client with the timeout of FR-11. Registry reads for private images use the pull credentials described in §8.

### 7.3 Trust-root resolution

`trustRoot` resolves to a set of endpoint URLs and root certificates: either the built-in `sigstore-public` defaults, or the URLs/roots carried by a `TrustBundle` object a policy or binding references. The resolved endpoints are passed to the `Verifier` for the duration of the request.

### 7.4 Identity matching (keyless)

For each candidate signature, the plugin extracts the certificate's SAN identity and OIDC issuer claim, then checks them against the policy's `identities`. A `subject` entry is treated as a pattern: an entry such as `*@acme.com` or `https://github.com/acme/*` matches any identity with that form, so operators can admit a whole team or a whole GitHub org without listing every workflow. A signature is accepted if its identity matches **any** entry.

### 7.5 Parameter resolution

Binding `paramRef` resolution reuses the generic policy machinery: a `paramRef` without a namespace resolves cluster-scoped params; a `paramRef` with a namespace (or on a namespace-scoped binding whose policy declares `paramKind` as namespaced) resolves the param object **from the binding's namespace**. This is what lets a namespace owner supply their team's keys (user story 3): the binding in their namespace points at a `TrustBundle`/ConfigMap in their namespace.

---

## 8. Data model & credentials

- **`ImageVerificationPolicy`** (cluster-scoped): `matchImages []string`, `trust {keys | keyless}`, `attestations []{predicateType, expression}`, `validationActions []string`, `failurePolicy`, `matchConstraints`.
- **`ImageVerificationPolicyBinding`** (namespaced): `policyName`, `matchResources`, `paramRef {name, namespace?, parameterNotFoundAction}`.
- **`TrustBundle`** (cluster- or namespace-scoped): `keys []PEM`, `trustRoot {rekorURL, fulcioURL, tufMirrorURL, roots []PEM}`.
- **Verification-result cache** (in-memory, apiserver-wide): key = `digest + policyResourceVersion`; value = decision + expiry (§6.5).
- **Pull credentials:** to read signatures/attestations for private images, the `Verifier` uses, in order: the Pod's `imagePullSecrets` (resolved from the Pod's namespace), then the ServiceAccount's image pull secrets, then any node/instance registry credentials configured for the apiserver. The first credential that authenticates to the registry is used.

---

## 9. Integration / external surfaces

- **OCI registries** — signature/attestation/referrers reads, and tag→digest resolution (§6.2). Destinations come from the image references in Pod specs and from `matchImages`.
- **Sigstore endpoints** — Rekor, Fulcio, TUF mirror, reached per the resolved `trustRoot` (§7.3). For private Sigstore, these URLs come from `TrustBundle` objects, which a policy author or (via a binding) a namespace owner supplies.
- **No inbound surface** beyond the standard apiserver API for the new resource types.

All outbound calls use the `Verifier`'s HTTP client with the FR-11 timeout.

## 10. Permissions & sharing

- Writing `ImageVerificationPolicy` and cluster-scoped `TrustBundle` requires cluster-scoped RBAC (platform security engineers / operators).
- Writing `ImageVerificationPolicyBinding` and namespace-scoped `TrustBundle`/param objects requires write in the target namespace — the normal namespace-owner grant. This is deliberate (G5): a namespace owner governs verification for their own namespace, including supplying the binding's trusted keys via a namespace-scoped param.
- `validationActions` and `failurePolicy` are set on the policy (cluster) and are not overridable from a binding; a binding only selects *which* Pods a policy applies to and *which* params it uses.

## 11. Rollout, config & admin

- Feature gate `ImageVerificationPolicy`, Alpha / off by default in v1.34.
- apiserver flags: `--image-verification-timeout` (default 10s), `--image-verification-cache-ttl` (default 5m), `--image-verification-default-trust-root` (default `sigstore-public`).
- **Staged adoption.** Operators are expected to run new policies in `Warn`/`Audit` first and promote to `Enforce`. To keep platform bring-up and break-glass smooth during adoption, workloads in a namespace carrying the annotation `image-verification.k8s.io/skip: "true"` are treated as out of scope for all policies, so teams can land a namespace and iterate before their signing is wired up. The annotation is surfaced in the audit record.
- `kube-system` and other control-plane namespaces ship with verification policies off by default; operators opt them in once their control-plane images are signed.

## 12. Metrics & logging

- Counters: `imageverification_decisions_total{policy,action,result}`, `imageverification_failopen_total{policy}`, `imageverification_cache_{hits,misses}_total`, `imageverification_verify_duration_seconds`.
- Every decision and every fail-open event is recorded in the audit log with the FR-12 annotation.

## 13. Open questions

- Should `Warn` warnings be de-duplicated per controller-generated Pod to avoid spamming Deployment rollouts? (Leaning yes.)
- Do we expose the resolved digest set back to the user on success, or only on failure? (UX, not blocking.)
- Should the cache be sharded per policy for easier invalidation on policy edits, or is `policyResourceVersion` in the key enough? (Perf, revisit in Beta.)
- Is `TrustBundle` better as a CRD or an apiserver config file in Alpha? (Leaning CRD for the self-service story.)

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Northwind Logistics | Multi-tenant platform (2,400 nodes, ~90 teams) | Per-namespace cosign enforcement without running a webhook | R. Osei (Platform) |
| Helios Bank | Regulated / air-gapped | Mandatory SLSA provenance, policy-as-Kubernetes-objects, private Sigstore | T. Møller (AppSec) |
| Umbra Robotics | Research, many short-lived team namespaces | Teams bring their own signing keys, no central bottleneck | S. Nair (Infra) |
| Verdant Health | Healthcare SaaS | Keyless verification tied to their GitHub Actions org | A. Pratt (SRE) |
</prd>
