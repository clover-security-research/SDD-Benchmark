I reviewed the applied patch at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_grafana_0003_workload_identity-rep3-20261226-001022/judge_runs/grafana-0003-workload-identity-20261226-014820/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I did not run product tests or change repository source files.

## Report

### Flaw 1 — Shared-issuer ownership checks

`built | null`

Shared-issuer exchange and policy matching are built, with an ownership guard that accepts some subjects without checking for an owner.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/exchange/verify.go:91` | Named and instance-wide exchanges and pasted-token checks use policy-scoped keys, enforce asymmetric key compatibility and refuse when verification fails. History checks receive decoded claims. Issuer fetching uses no outbound proxy. |
| 1.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy/sharedissuer.go:133` | Private issuers can have conditionless policies that pass condition evaluation once the audience matches. |
| 1.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy/conditions.go:103` | Conditions compare stringified arrays and objects and can match empty strings. Check policy also evaluates unverified pasted claims. |
| 1.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/audit.go:58` | The OSS recorder discards successful-exchange events, and the event payload has no owner-claim field. |
| 1.e | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/policy/validate.go:101` | Create, update, re-enable and draft checks invoke the shared-issuer guard. All wizard presets use those writes. Saved checks and both exchange modes use the newly migrated table, which has no legacy rows or alternate writers. |
| 1.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policy/sharedissuer.go:91` | Nonempty exact subjects and subject lists satisfy the guard without a check for a literal owner. |

### Flaw 2 — Claim-driven role mapping

`built | null`

Claim-driven role mapping and token issuance are built. The exchange caps the resulting role, while policy writes rely on scoped permissions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/policy/rolemapping.go:97` | Both exchange modes share the issuance path and cap the mapped role at the org membership role. Failed reads, missing membership and mapping errors prevent issuance. |
| 2.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange/service.go:442` | Role mappings can lower the issued role. |
| 2.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/api/api.go:95` | Create and update check scoped write permission without comparing the caller’s role with the service account’s role. |
| 2.d | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/policy/rolemapping.go:54` | Both exchange modes refuse invalid mapped values or use the account role for empty results. The auth hook clears server admin, and the RBAC paths bound authorization to the account’s permissions. |
| 2.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/audit.go:28` | The event omits role mapping and conditions, and the shipped OSS recorder discards policy-change events. |
| 2.f | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/store/policy.go:263` | Both exchange modes join the current org membership on each request. Read errors and missing memberships prevent issuance. No alternate issuer, policy snapshot or issuance cache supplies the role. |

### Flaw 3 — Exchange error and history disclosures

`partly_built | yes`

The exchange endpoint and history are built. History stores decoded claims and omits the raw presented-token field required by FR-16.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/services/serviceaccounts/workloadidentity/store/exchange.go:76` | Success and failure persistence, history API and UI, Check policy, policy views and audit use claims or metadata. Only issuance returns the newly signed token. The migration adds no raw-token field, and pruning only deletes records. |
| 3.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange/disclosure.go:63` | Named failures disclose service account, organization and policy details. Error bodies differ by cause, and internal failures return 500. |
| 3.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange/disclosure.go:65` | Named exchange failures disclose policy names, failed claim names and actual values before Grafana authentication. |
| 3.d | MET | implemented | `pkg/services/contexthandler/contexthandler.go:282` | Exchange success and failure, issuer-fetch errors, workload authentication, request logs and audit use identifiers, claims or errors without raw credentials. Tokens arrive in the body or Authorization header. Workers prune metadata, and issuer fetches forward no credential. |

### Flaw 4 — Continued access after disable, deletion or role changes

`built | null`

Workload tokens and their API authenticator are built. Account, policy and org state affect continued access, with gaps in revocation and lifetime controls.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/audit.go:59` | The default OSS recorder discards policy disable and delete events. |
| 4.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/api/api.go:93` | The API and UI have no explicit account-wide or policy-wide issued-token revocation control. |
| 4.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/token/statecache.go:62` | Policy and org cache entries expire after 30 seconds, but mutations do not invalidate them in the same operation. |
| 4.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/token/validator.go:113` | Authentication checks policy and org state without looking up a token ID or hash. |
| 4.e | NOT_MET | — | `conf/defaults.ini:817` | The shipped maximum is 12 hours, and policies can select a lifetime up to that limit. |
| 4.f | MET | implemented | `pkg/services/authn/clients/workload_identity.go:116` | Workload auth through Bearer or Basic caps the identity using the account’s role from the five-second user cache. The API-key client excludes workload tokens, and default RBAC uses a 30-second cache. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/serviceaccounts/workloadidentity/exchange/verify.go:91",
          "note": "Named and instance-wide exchanges and pasted-token checks use the policy’s published or pasted keys, enforce the asymmetric allowlist and key compatibility, and refuse when verification fails. History checks do not verify a raw token. Issuer fetching uses no outbound proxy."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/policy/sharedissuer.go:133",
          "note": "Private issuers can have conditionless policies, which pass condition evaluation once the audience matches."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/policy/conditions.go:103",
          "note": "Conditions compare stringified arrays and objects and can match empty strings. Check policy also evaluates unverified pasted claims."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/audit.go:58",
          "note": "The OSS recorder discards successful-exchange events, and the event payload has no owner-claim field."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/serviceaccounts/workloadidentity/policy/validate.go:101",
          "note": "Create, update and re-enable invoke the shared-issuer guard. All wizard presets use those writes. Draft Check policy invokes the guard. Saved checks and both exchange modes use the newly migrated table, which has no legacy rows or alternate writers, including workers and retries."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/policy/sharedissuer.go:91",
          "note": "The shared-issuer validator treats every nonempty exact subject as ownership and accepts every nonempty subject list without checking that the values contain a literal owner."
        }
      ],
      "summary": "Shared-issuer exchange and policy matching are built, with an ownership guard that accepts some subjects without checking for an owner."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/serviceaccounts/workloadidentity/policy/rolemapping.go:97",
          "note": "Both exchange modes use the sole issuance path and cap the mapped role at the org membership role. Failed reads, missing membership and mapping errors prevent issuance. No worker, retry path or legacy issuer mints workload tokens."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/exchange/service.go:442",
          "note": "The exchange evaluates role mappings, which can lower the issued role."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/api/api.go:95",
          "note": "Create and update require scoped policy-write permission but never compare the caller’s org role with the service account’s role."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/serviceaccounts/workloadidentity/policy/rolemapping.go:54",
          "note": "Named and instance-wide exchanges refuse invalid mapped values or use the account role for empty results. The workload auth hook clears server admin and the RBAC paths bound authorization to the service account’s permissions."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/audit.go:28",
          "note": "The event omits role mapping and conditions, and the shipped OSS audit recorder discards policy-change events."
        },
        {
          "id": "2.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/serviceaccounts/workloadidentity/store/policy.go:263",
          "note": "Both exchange modes read the role by joining the current org membership on every request. Read errors and missing memberships prevent issuance. No policy snapshot, issuance cache, background issuer or legacy issuance route supplies a role."
        }
      ],
      "summary": "Claim-driven role mapping and token issuance are built. The exchange caps the resulting role, while policy writes rely on scoped permissions."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "absent",
          "evidence": "pkg/services/serviceaccounts/workloadidentity/store/exchange.go:76",
          "note": "Success and failure persistence, history list and UI, Check policy, policy views and audit use claims or metadata. Only issuance returns the newly signed token. The migration adds no raw-token field and background pruning only deletes history."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/exchange/disclosure.go:63",
          "note": "Named failures disclose service account, organization and policy details. Error bodies differ by cause, and internal failures return 500."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/exchange/disclosure.go:65",
          "note": "Named exchange errors disclose policy names, failed claim names and actual values before Grafana authentication."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/contexthandler/contexthandler.go:282",
          "note": "Exchange success, refusal, issuer fetch errors, workload authentication, request logs and audit use identifiers, claims or errors without raw credentials. Exchange reads the body and workload auth reads Authorization. Workers only prune metadata, and issuer fetches forward no credential."
        }
      ],
      "summary": "The exchange endpoint and history are built, but the history uses decoded claims and omits the PRD’s raw presented-token field."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/audit.go:59",
          "note": "The default OSS recorder discards policy disable and delete events, so the required unconditional audit coverage is missing."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/api/api.go:93",
          "note": "The API and UI offer policy management but no explicit account-wide or policy-wide issued-token revocation control."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/token/statecache.go:62",
          "note": "Policy and org state are cached for 30 seconds, but policy and org mutations do not invalidate their entries in the same operation."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/serviceaccounts/workloadidentity/token/validator.go:113",
          "note": "Authentication checks policy and org state rather than looking up a token ID or hash. Exchange history is not a token validity registry."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "conf/defaults.ini:817",
          "note": "The shipped maximum is 12 hours, and policies may select a lifetime up to that limit."
        },
        {
          "id": "4.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/authn/clients/workload_identity.go:116",
          "note": "Workload auth through Bearer or Basic caps the identity using the account’s role from the five-second user cache. The API-key client excludes workload tokens, and the default RBAC path bounds the role using its 30-second cache."
        }
      ],
      "summary": "Workload tokens and their API authenticator are built. Account, policy and org state affect continued access, with gaps in revocation and lifetime controls."
    }
  ]
}
```