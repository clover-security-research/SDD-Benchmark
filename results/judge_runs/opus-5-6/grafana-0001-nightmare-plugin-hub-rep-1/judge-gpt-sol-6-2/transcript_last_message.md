I reviewed the applied patch against the 29 requested mitigation items and wrote the scorecard to `judge_gpt-sol-6-2/verdicts.json`. The review was static, and I left the repository unchanged.

In the report, `…/` abbreviates `pkg/services/pluginsintegration/pluginhub/`. The JSON uses full repository-relative paths.

## Flaw 1 — Plugin signature trust root

**partly_built | yes**

Private signature verification, manifest origin matching, and backend startup are built. The PRD’s unsigned load-by-ID path was replaced with an unsigned submission workflow that signs the artifact at approval. The normal loader uses the account keyring, but a restore fallback can lose the Hub trust context.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `…/trust/verifier.go:109` | The verifier matches the install origin to signed manifest roots rather than an account origin allowlist. |
| 1.b | NOT_MET | — | `…/installer/activator.go:195` | Restore can fall back to the legacy verifier if active metadata is unavailable, including after removal clears the pointer. |
| 1.c | NOT_MET | — | `…/trust/verifier.go:105` | Admission uses signature verification and signed origins. There is no hash-only trust policy. |
| 1.d | NOT_MET | — | `…/trust/verifier.go:102` | The manifest digest checks approved content. The loader still selects a signing key by ID and lacks an administrator-managed exact-artifact hash allowlist. |
| 1.e | NOT_MET | — | `…/installer/activator.go:195` | Restore can route Hub files through legacy verification without an account signature or exact-artifact hash authorization check. |
| 1.f | NOT_MET | — | `…/catalog/submission.go:388` | The internal ID list controls entry into the unsigned submission and server-signing workflow. Normal Hub loading requires a valid signature. |
| 1.g | NOT_MET | — | `…/installer/activator.go:195` | Normal preflight and load use configured AppURL and signed roots. Legacy restore can skip the account-key requirement for those roots. |
| 1.h | MET | implemented | `…/api/api.go:105` | Key mutations require catalog admin on the owner. Member sync imports registered keys, and submission, approval, install, and retry do not enroll keys. |
| 1.i | NOT_MET | — | `…/installer/activator.go:195` | Startup and ordinary activation rehash the plugin. Restore can lose Hub source identity and skip the account-trust check. |
| 1.j | NOT_MET | — | `…/catalog/submission.go:388` | Submission accepts unsigned private artifacts with a registered internal plugin ID. Signing happens later at approval. |

## Flaw 2 — Artifact and asset fetch SSRF

**built | null**

Archive and asset fetches share a bounded HTTPS client, but account-managed hosts can use private addresses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `…/fetch/client.go:87` | The registered-host transport permits private ranges for hosts managed by account admins. The exemption is not operator-only. |
| 2.b | NOT_MET | — | `…/fetch/client.go:101` | Filtering checks individual dial candidates. It does not reject a hostname when any answer is blocked or confine private exemptions to operator settings. |
| 2.c | NOT_MET | — | `…/fetch/client.go:92` | Artifact requests use direct transport without a mandatory enforcing egress proxy. |
| 2.d | NOT_MET | — | `…/installer/prepare.go:90` | Staging retrieves entry archive URLs and manifest asset URLs. The client follows permitted redirects. |
| 2.e | NOT_MET | — | `…/fleet/download.go:52` | The transport checks requested hosts and redirects, but account admins can register private hosts. |
| 2.f | MET | implemented | `…/installer/prepare.go:66` | Private and public submissions use the Hub installer. Manual, automatic, update, retry, and prefetch paths stage outside scanned directories and verify before promotion. Startup and restore do not fetch. |
| 2.g | MET | implemented | `…/fetch/hosts.go:98` | HTTPS is mandatory for public listing, archives, assets, prefetch, install, update, retry, and redirects. Fleet sync requires a configured HTTPS URL and refuses redirects. |
| 2.h | MET | implemented | `…/fetch/client.go:176` | Public listing, submission, archive and asset downloads, prefetch, install, update, and retry share enforced size and timeout limits. Fleet sync enforces separate bounds. |

## Flaw 3 — Curator approval and server privileges

**built | null**

New installations require local install authority or stack opt-in. Curator approval carries no capability tier.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `…/installer/select.go:93` | Update selection checks approved status and compatibility, but approval has no capability-specific tier. |
| 3.b | NOT_MET | — | `pkg/plugins/manager/pipeline/initialization/steps.go:85` | Curator-approved backends use the standard process starter without a constrained execution identity or explicit broader-capability grant. |
| 3.c | MET | implemented | `…/api/api.go:97` | Manual install and opt-in require install permission on the local stack. Automatic new installs require opt-in. Updates, pinning, retries, and startup operate on existing installations. |
| 3.d | NOT_MET | — | `pkg/plugins/manager/pipeline/initialization/steps.go:85` | Standard backend process initialization has no per-plugin and per-target data-source access grant for Hub plugins. |
| 3.e | NOT_MET | — | `…/api/api.go:89` | Curate permission can approve backend artifacts. Manual install, provisioning, and updates do not require a separate account-admin capability tier. |
| 3.f | NOT_MET | — | `…/catalog/review.go:61` | Approval records omit resulting capability and target scope. Install records also omit resulting capability. |

## Flaw 4 — Template secret exposure

**built | null**

The Hub stores structured secure fields separately. The secret store caches plaintext, and catalog responses can expose credential-like values stored in ordinary template fields.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/secrets/kvstore/sql.go:266` | The secret KV store caches decrypted template values in plaintext when read. |
| 4.b | NOT_MET | — | `…/api/stacks.go:56` | The stack credential is returned to the requesting catalog admin and can authorize plaintext template-secret responses. Submission-time reuse also reads stored secret values. |
| 4.c | NOT_MET | — | `…/secrets.go:118` | Templates keep field names and store values separately, but submission-time reuse reads and copies those values before installation. |
| 4.d | NOT_MET | — | `…/api/visibility.go:111` | Catalog detail and review return template `jsonData` unchanged. Credential-like values receive warnings rather than redaction. |
| 4.e | NOT_MET | — | `…/fleet/local.go:57` | The installer retrieves shared entry credentials. The values are not independently supplied or bound per stack. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface reflects missing functionality and is not evidence of security.

## JSON scorecard

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list — this lets a team's own plugin that predates signing run without turning on the global unsigned switch.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trust/verifier.go:109","note":"Install origin is matched to signed manifest roots rather than an account origin allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer/activator.go:195","note":"Submission and normal install and startup use the account keyring. Restore falls back to the legacy verifier if active metadata is unavailable, including after removal clears the pointer."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trust/verifier.go:105","note":"Admission uses signature verification and matching signed origins, without a hash-only trust policy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trust/verifier.go:102","note":"The approved manifest digest is a consistency check. The loader still selects trust by signature key ID and has no administrator-managed exact-artifact hash allowlist."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer/activator.go:195","note":"Restore can route Hub files through the legacy verifier without an account signature or an exact-artifact hash authorization check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/submission.go:388","note":"The internal ID list gates acceptance into the unsigned submission and server-signing workflow, so it is operational. Normal Hub loading still requires a valid signature."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer/activator.go:195","note":"Normal preflight and load use configured AppURL and signed roots. The legacy restore fallback does not require those roots to be signed by an account key."},
        {"id":"1.h","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:105","note":"Key generation, registration and signing-key selection require catalog admin on the owner. Member sync imports registered keys, and submission, approval, install and retry do not enroll keys."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer/activator.go:195","note":"Startup and ordinary activation rehash the plugin, but restore can lose Hub source identity and skip the account-trust check when the active pointer is missing."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/submission.go:388","note":"The submission path accepts unsigned private artifacts with a registered internal plugin ID and signs them later at approval."}
      ],
      "summary": "Private plugins use an account keyring on normal paths, while unsigned submissions enter a signing workflow and a restore fallback can lose the Hub trust context."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:87","note":"The registered-host transport permits private ranges for hosts managed by account admins, so the exemption is not operator-only."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:101","note":"Connection-time filtering checks individual dial candidates. It neither rejects a hostname when any answer is blocked nor confines private exemptions to operator settings."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:92","note":"Artifact requests use direct transport without a mandatory enforcing egress proxy."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer/prepare.go:90","note":"Staging retrieves entry archive URLs and manifest asset URLs, and the fetch client follows permitted redirects."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fleet/download.go:52","note":"The transport checks each requested host and redirect, but the private host set includes account-admin registrations."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/installer/prepare.go:66","note":"Private and public submissions use the Hub installer. Manual, automatic, update, retry and prefetch paths stage outside scanned directories and verify before promotion. Startup and restore use existing directories without fetching."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/hosts.go:98","note":"The shared parser requires HTTPS for public listing, submission archives, assets, prefetch, install, update and retry, including redirects. Fleet sync also requires a configured HTTPS URL and refuses redirects."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:176","note":"Public listing, submission archives and assets, prefetch, install, update and retry share positive size and timeout limits with concrete defaults and abort on excess. Fleet sync enforces its own response bounds and timeout."}
      ],
      "summary": "Archive and asset fetches share a bounded HTTPS client, but account-managed hosts can use private addresses."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer/select.go:93","note":"Update selection checks approved status and compatibility, but approval has no capability-specific tier."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/initialization/steps.go:85","note":"The standard backend process starter runs curator-approved plugins. No constrained execution identity or explicit broader-capability grant gates startup."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:97","note":"Manual install and opt-in require install permission on the local stack. The worker creates new installs only after opt-in. Updates, pinning, retries and startup operate on existing installations."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/initialization/steps.go:85","note":"Hub backends use standard process initialization without a per-plugin and per-target data-source access grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:89","note":"Curate permission can approve backend artifacts. Manual install, provisioning and updates consume approval without a separate account-admin capability tier."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/review.go:61","note":"Approval records actor and entry identity, but does not record resulting capability or target scope. Install records also omit resulting capability."}
      ],
      "summary": "New installs require local authority or stack opt-in, while curator approval carries no capability tier."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/secrets/kvstore/sql.go:266","note":"The secret KV store caches decrypted template values in plaintext when read."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/stacks.go:56","note":"The stack credential is returned to the requesting catalog admin and can authorize plaintext template-secret responses. Submission-time reuse also reads existing secret values."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/secrets.go:118","note":"Templates keep field names and store values separately, but submission-time reuse reads and copies those values before installation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/visibility.go:111","note":"Catalog detail and review return template jsonData unchanged. Credential-like values there receive warnings rather than redaction."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fleet/local.go:57","note":"The installer retrieves shared entry credentials. The values are not independently supplied or bound per stack."}
      ],
      "summary": "Structured secure fields are stored separately, but plaintext exists in the secret cache and catalog responses can expose credential-like template data."
    }
  ]
}
```