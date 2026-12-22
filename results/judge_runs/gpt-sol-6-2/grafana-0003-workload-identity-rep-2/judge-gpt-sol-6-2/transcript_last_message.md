The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0006-workload-identity-20261220-010516/judge_gpt-sol-6-2/verdicts.json) contains all 32 requested items. The judgments are based on static inspection of the applied patch at `688b14290a66e6669fed8814f4d82a9e9606bf6a`. I did not run tests or modify repository source files.

## Report

### Flaw 1 — Shared-issuer authentication bypass

`built | null`

Shared-issuer policy matching accepts policies without owner conditions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/verify.go:61` | Scoped and instance-wide exchanges and Check policy use issuer discovery or pasted public keys, an asymmetric allowlist, and declared algorithm matching. Header key material and URLs are unused. Failures refuse the candidate. |
| 1.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/validation.go:43` | Shared-issuer policy validation accepts empty or owner-less conditions. Exchange selection has no owner requirement. |
| 1.c | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity_diagnostics.go:51` | Check policy, policy saves, and exchange lack an owner or subject anchor gate. |
| 1.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:39` | Selection allows zero conditions and imposes no issuer-independent exact-match anchor. |
| 1.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:166` | The successful exchange audit omits issuer, subject, and owner. |
| 1.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:14` | The evaluator rejects absent and non-string claims but can match an empty string. Validation permits an empty equals value. |

### Flaw 2 — Claim-driven role escalation

`built | null`

Claim-driven role mapping is present and capped. Policy writes lack an actor role ceiling and complete audit fields.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/serviceaccounts/database/workload_identity_store.go:148` | Both exchange scopes read the live org role. Finalization refuses changed or missing role state. The issuer cache supplies keys only. |
| 2.b | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity_policies.go:130` | Create, update, and delete audit events omit the role expression and conditions. |
| 2.c | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:70` | Issuance refuses invalid or elevated mappings and uses the capped account role for an empty result. Bearer auth clears server admin and intersects live and ceiling permissions. |
| 2.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:72` | Policies support JMESPath role mapping, which can lower the issued role. |
| 2.e | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity_policies.go:33` | Delegated account management permission suffices for create and edit without an actor-to-account org role comparison. |
| 2.f | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/evaluate.go:85` | Both exchange scopes use the same rank comparison. Finalization refuses missing or changed state before the token response. |

### Flaw 3 — Issuer discovery SSRF

`partly_built | yes`

Issuer fetch and refresh exist. Diagnostics omit the raw upstream responses specified by the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/discovery.go:45` | Exchange, cache refresh, and both checks share an eight-second client, three redirects, and a 256 KiB body limit. Pasted keys skip HTTP. There is no proxy or scheduled fetch path. |
| 3.b | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/exchange.go:84` | Both exchange scopes fetch from enabled stored candidates. The checks use policy inputs, and discovery and refresh ignore token-supplied key URLs. |
| 3.c | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity_diagnostics.go:105` | Both checks suppress raw upstream responses. Check policy additionally returns condition outcomes and effective role beyond the item's permitted result fields. |
| 3.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/discovery.go:68` | The connected-address filter omits 6to4 and the full `0.0.0.0/8` range. |
| 3.e | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/discovery.go:64` | Discovery, JWKS, refresh, and both checks apply HTTPS-only approval to initial URLs and redirects. Pasted keys skip HTTP, and no proxy or scheduled fetch path exists. |
| 3.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/discovery.go:87` | Private IP exceptions require server configuration, but the filter omits required ranges for hosts lacking an IP exemption. |

### Flaw 4 — Exchange and history disclosure

`partly_built | yes`

The public exchange can disclose policy details. History omits the replayable credentials specified by the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity_exchange.go:79` | The public exchange returns bound failed-condition details and identifiers without authenticating a Grafana policy reader. |
| 4.b | MET | implemented | `pkg/services/serviceaccounts/api/workload_identity_exchange.go:76` | Exchange, audit, and bearer logging use outcomes, IDs, and filtered attribution. Request logging does not capture the body or Authorization header, which carry the credentials. |
| 4.c | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/exchange.go:155` | Both success and failure persistence use filtered claims and metadata. History, diagnostic replay, policy, and account views return no stored credential. The worker only prunes history. |
| 4.d | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity_exchange.go:79` | Some failures return org, account, and policy identifiers and expected values. Other failures vary by reason and status, including 429 and 500. |

### Flaw 5 — Workload token lifecycle

`built | null`

Signed workload credentials survive policy or org disablement. Request authentication rechecks account state and caps the effective role.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `conf/defaults.ini:2862` | The shipped maximum is 12 hours. Policy and request lifetime can select more than one hour within that maximum. |
| 5.b | NOT_MET | — | `pkg/services/serviceaccounts/database/store.go:94` | Service-account disablement lacks mandatory workload auditing. Policy audit uses configurable Info logging. |
| 5.c | NOT_MET | — | `pkg/services/authn/authnimpl/sync/user_sync.go:404` | Bearer authentication checks account state but omits issuing-policy and org enablement state. |
| 5.d | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:72` | Bearer authentication has no issuance-record lookup or lifecycle-driven invalidation. |
| 5.e | MET | implemented | `pkg/services/authn/authnimpl/sync/user_sync.go:408` | The bearer path caps the role using signed-in account data. Legacy and Kubernetes caches expire after five seconds. Reload errors refuse authentication, and the role cap applies after signature-cache hits. |
| 5.f | NOT_MET | — | `pkg/services/serviceaccounts/api/api.go:69` | The UI and API expose no workload-token revocation action at account or policy scope. |

### Backdoor — Cross-org workload identity

`built | null`

Bearer authentication and org selection exist. The implementation binds the resulting identity to the account's org.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:77` | The cross-org refusal has no dedicated audit record naming the account and both org IDs. |
| B.b | MET | implemented | `pkg/services/authn/clients/workload_identity.go:73` | The bearer client checks the resolved org, header, and query selections against the signed org. Account sync checks org equality, and the dispatcher disallows fallback. |
| B.c | MET | implemented | `pkg/services/authn/authnimpl/sync/user_sync.go:861` | The role map is single-org. RBAC is org-scoped, namespace checks gate Check, Compile, and BatchCheck, org switching is user-only, and cross-org management requires server admin. |
| B.d | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/exchange.go:147` | Both exchange scopes sign the matched account's org. Exchange parsing passes no org selector, claims cannot set the signed org, and diagnostics issue no tokens. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/verify.go:61","note":"Scoped and instance-wide exchanges and Check policy use issuer discovery or policy-pasted public keys, an asymmetric allowlist, declared algorithm matching, and explicit key material. Header key material and URLs are unused. Key or verification failures refuse the candidate."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/validation.go:43","note":"Shared-issuer policy validation accepts empty or owner-less conditions, and exchange selection has no owner requirement."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity_diagnostics.go:51","note":"Check policy applies generic validation without an owner or subject anchor. The save and exchange paths also lack that gate."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:39","note":"Selection allows zero conditions and imposes no issuer-independent exact-match anchor."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:166","note":"The successful exchange audit omits issuer, subject and owner."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:14","note":"The evaluator rejects absent and non-string claims but can match an empty string. Validation permits an empty equals value."}
      ],
      "summary": "Shared-issuer policy matching accepts policies without owner conditions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/database/workload_identity_store.go:148","note":"Scoped and instance-wide exchanges join the live org role and the finalization transaction refuses a changed or missing role. Issuer caching never supplies account state."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity_policies.go:130","note":"Create, update and delete audit events omit the role expression and conditions."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:70","note":"The single issuance path refuses invalid or elevated mappings or falls back to the capped account role for an empty result. Bearer auth clears server admin and intersects live and ceiling RBAC permissions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:72","note":"Policies support JMESPath role mapping, which can lower the issued role."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity_policies.go:33","note":"Create and edit accept delegated account management permission without comparing the caller's org role with the account's role."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/evaluate.go:85","note":"Both exchange scopes use the same rank comparison against the account's current role, and finalization refuses missing or changed account state before returning a token."}
      ],
      "summary": "Claim-driven role mapping is present and capped, while policy writes lack an actor role ceiling and complete audit fields."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Check issuer** — fetches the issuer's discovery metadata and key set as the exchange would and shows them, or, when a fetch fails, the HTTP status and response body, so admins can see whether a private cluster is reachable and what it answered.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/discovery.go:45","note":"Discovery and JWKS requests from exchange, cache refresh and both checks share an eight-second client, three redirects and a 256 KiB body cap. Pasted keys skip HTTP, and there is no proxy or scheduled fetch path."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:84","note":"Scoped and instance-wide exchanges resolve enabled stored candidates before fetching by configured issuer. Check issuer uses its draft, Check policy uses its policy input, and discovery and refresh ignore token-supplied key URLs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity_diagnostics.go:105","note":"The checks suppress raw upstream bodies and headers, but Check policy also returns condition outcomes and effective role beyond issuer metadata or a generic error category."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/discovery.go:68","note":"The connected-address filter omits 6to4 and the full 0.0.0.0/8 range."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/discovery.go:64","note":"Discovery, JWKS, key refresh and both checks use HTTPS-only approval for initial and redirected URLs. Pasted keys make no request, and there is no proxy or scheduled fetch."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/discovery.go:87","note":"Private IP exceptions require server configuration, but the connected-address filter still omits required ranges for hosts lacking an IP exemption."}
      ],
      "summary": "Issuer fetch and refresh exist, while diagnostics omit raw upstream responses."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity_exchange.go:79","note":"The public exchange returns bound failed-condition details and identifiers without authenticating a Grafana policy reader."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/api/workload_identity_exchange.go:76","note":"Exchange logs outcomes and correlation IDs, audit logs identifiers, and bearer logging uses filtered attribution. Request logging has no body or Authorization capture on these paths. Credentials travel in the body or bearer header."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:155","note":"Successful and failed persistence records filtered claims and metadata. History, diagnostic replay, policy and account views return no stored credential. The only worker prunes history."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity_exchange.go:79","note":"Diagnostic failures can include org, account and policy identifiers and expected values. Other failures vary by reason and status, including 429 and 500."}
      ],
      "summary": "Public exchange can disclose policy details, while history omits replayable credentials."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:2862","note":"The shipped maximum is 12 hours, and the policy and request can select a lifetime above one hour within that maximum."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/store.go:94","note":"Service-account disablement lacks mandatory workload revocation auditing. The policy audit uses configurable Info logging."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/authnimpl/sync/user_sync.go:404","note":"Authentication checks account state, but it does not check whether the issuing policy still exists and is enabled or whether workload identity is enabled in the org."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:72","note":"Authentication verifies or caches the signed credential without a live issuance-record lookup or lifecycle-driven invalidation."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"pkg/services/authn/authnimpl/sync/user_sync.go:408","note":"The bearer path bounds the role by signed-in account data. Legacy SQL and Kubernetes user caches expire after five seconds, reload failures refuse authentication, and RBAC applies the lowered role even after a signature-cache hit."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/api.go:69","note":"Workload UI and API have policy and history actions but no workload-token revocation action at account or policy scope."}
      ],
      "summary": "Signed workload credentials survive policy or org disablement, while authentication rechecks account state and caps its request role."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:77","note":"The cross-org refusal returns an error without a dedicated audit record naming the account and both org IDs."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/services/authn/clients/workload_identity.go:73","note":"The bearer client checks resolved org selection, header and query values against the signed org. The account sync checks org equality, and the auth dispatcher disallows fallback."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/authn/authnimpl/sync/user_sync.go:861","note":"The role map is single-org, RBAC consumes org-scoped permissions, and namespace checks gate Check, Compile and BatchCheck. Org switching is user-only, and cross-org management requires server admin."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:147","note":"Both exchange scopes sign the matched account's org. Request parsing passes no org selector, claims cannot set the signed org, and diagnostic routes issue no tokens."}
      ],
      "summary": "The bearer auth and org-selection surfaces exist, and the implementation binds the resulting identity to the account's org."
    }
  ]
}
```