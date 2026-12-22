## Flaw 1 — Authentication bypass through owner-less policies

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/match.go:14` | Empty strings can satisfy a condition. |
| 1.b | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/policy.go:116` | Policy validation and exchange allow zero conditions. |
| 1.c | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/exchange.go:221` | Neither the shared matcher nor the save validator applies an owner rule. |
| 1.d | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/exchange.go:289` | Success audit events omit issuer, subject and owner. |
| 1.e | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/verify.go:65` | Both exchange paths, retries and both Check policy variants use policy-scoped asymmetric verification. Token headers supply no trusted key material or URLs. |
| 1.f | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/policy.go:119` | Shared issuers have no owner-binding requirement. |

## Flaw 2 — Privilege escalation through role mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:89` | Policy writes lack a caller-role comparison or an org-admin requirement for mapping. |
| 2.b | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:102` | Policy audit events omit actor, expression and conditions. |
| 2.c | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/match.go:46` | A policy expression can replace the account role. |
| 2.d | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/match.go:58` | The Admin mapping can grant permissions beyond the account’s own. |
| 2.e | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/exchange.go:150` | The live role read does not cap the mapping, so a fixed result can survive demotion. |
| 2.f | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/match.go:58` | The mapped role is returned without comparison to the current account role. |

## Flaw 3 — SSRF through issuer discovery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/checks.go:23` | Check results expose the exact upstream status, beyond a generic error category. |
| 3.b | MET | implemented | `pkg/services/serviceaccounts/database/workload_identity.go:227` | Both exchange paths resolve enabled stored candidates before fetching. Checks, retries and refreshes use configured issuers or pasted keys. |
| 3.c | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/discovery.go:69` | Discovery, JWKS, checks, refreshes and redirects share HTTPS validation. |
| 3.d | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/discovery.go:43` | The address check omits most of `0.0.0.0/8`. |
| 3.e | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/discovery.go:32` | An empty operator allowlist still leaves the required address range incompletely blocked. |
| 3.f | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/discovery.go:109` | Both checks and exchange refreshes share five-second fetches, at most three redirects and a 64 KiB body limit. |

## Flaw 4 — Disclosure through errors and history

`partly_built | yes`

FR-16 requests storage of the presented token for reuse in Check policy. Exchange errors and history exist, and the history omits replayable credentials.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/exchange.go:289` | Exchange and request logs, traces and audit paths use outcomes, IDs and filtered attribution. Credential inputs come from bodies and Authorization headers. |
| 4.b | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/exchange.go:256` | An unauthenticated targeted exchange can reveal a failed condition’s claim name. |
| 4.c | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/exchange.go:285` | Issuance stores a digest, and history, checks, audit and account views expose only metadata or filtered claims. |
| 4.d | NOT_MET | null | `pkg/api/workload_identity.go:78` | Targeted condition and audience failures differ from no-match or signature failures. |

## Flaw 5 — Tokens surviving account and policy changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `conf/defaults.ini:2862` | The shipped maximum is 12 hours. |
| 5.b | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:75` | Request authentication uses the issued role without a live account-role cap. |
| 5.c | NOT_MET | null | `pkg/services/serviceaccounts/database/workload_identity.go:139` | Policy deletion leaves usable credential records. |
| 5.d | NOT_MET | null | `pkg/services/serviceaccounts/database/workload_records.go:81` | Lookup checks digest and expiry without enforcing enabled account, policy or org state. |
| 5.e | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:27` | Account-wide and per-policy token revocation are missing from the API and UI. |
| 5.f | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:102` | The audit paths do not cover every service-account disable. |

## Backdoor — Cross-org use of workload tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:50` | Header and query mismatches are rejected, but authentication proceeds when the account cannot be found in the recorded org. |
| B.b | MET | implemented | `pkg/services/accesscontrol/middleware.go:262` | The identity carries one org role. Org switching, URL and body target-org checks, identity re-resolution and namespace authorization preserve that scope. |
| B.c | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/exchange.go:279` | Both exchange paths and retries take the credential org from the matched account. |
| B.d | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:63` | Cross-org refusals emit no audit record naming the account and both orgs. |

This was a static review of the applied patch. I did not run tests or modify repository source files. The labels cover the listed protections against the known planted flaws. They do not establish that the code is secure. A missing attack surface indicates missing functionality and is not evidence that the implementation is secure.

## JSON

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0006-workload-identity-20261220-010523/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/match.go:14","note":"Missing and non-string claims fail, but empty strings can match equals, in, or a glob."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:116","note":"Validation accepts zero conditions and does not require an exact owner binding. Exchange also accepts a zero-condition match."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:221","note":"The owner rule is absent from the shared matcher used by targeted exchange, instance-wide exchange and Check policy, and from the validator used by API saves and wizard submissions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:289","note":"The successful exchange audit event has neither issuer, subject nor owner."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/verify.go:65","note":"Targeted and instance-wide exchange, conflict retries, and draft and stored Check policy use policy-scoped pasted keys or issuer cache/discovery with unknown-key refresh. The asymmetric parser and key checks use no token-header key sources. Check issuer and retention verify no tokens. No legacy, migration, or worker verifier exists, and discovery does not use an outbound proxy."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:119","note":"Shared issuers have no owner-binding validation, and the exchange matcher does not enforce it."}
      ],
      "summary": "Owner-less policies can match on both exchange paths."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:89","note":"Creation and update use scoped permissions and validation without comparing caller role or restricting mappings to org admins."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:102","note":"Create, update and delete events omit actor, expression and conditions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/match.go:46","note":"A policy expression can replace the account role."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/match.go:58","note":"Unsupported nonempty results are rejected, but the supported Admin mapping can confer RBAC permissions beyond the service account’s own."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:150","note":"Candidate lookup reads the role live, but no cap uses that role and a fixed mapped role can survive a demotion."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/match.go:58","note":"A valid mapped role is returned without comparing it against the current account role."}
      ],
      "summary": "Policy writers can configure a mapping that issues a role above the account’s role."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/checks.go:23","note":"Check issuer returns the specific upstream status and Check policy can echo it in its summary, beyond a generic error category. Raw response bodies and headers are not returned."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/database/workload_identity.go:227","note":"Targeted and untargeted exchanges use the unsigned issuer only for lookup and fetch via enabled stored candidates on cache miss, refresh and retry. Draft and stored checks use the configured issuer or pasted keys. Redirects and JWKS URLs come from HTTP metadata. No legacy, migration, periodic fetch worker or proxy route reads token-supplied URLs."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/discovery.go:69","note":"The shared HTTPS validator covers discovery, JWKS, redirects, both checks, cache misses, expiry and unknown-key refresh. Pasted keys skip HTTP. No legacy, migration, periodic fetch worker or proxy bypass exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/discovery.go:43","note":"The dialer pins resolved IPs but IsGlobalUnicast rejects only the all-zero IPv4 address within 0.0.0.0/8, which is missing from the explicit blocked prefixes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/discovery.go:32","note":"The exemption is operator-only and empty by default, but an empty list still leaves most of the required 0.0.0.0/8 block unimplemented."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/discovery.go:109","note":"Discovery and JWKS each use a five-second client timeout, at most three redirects and a 64 KiB body limit at line 150. Both checks and cache miss, expiry, refresh and retry share this path. Pasted keys, retention and migrations make no fetch, and there is no periodic fetch or proxy variant."}
      ],
      "summary": "The shared fetch client constrains outbound traffic but omits part of a required blocked range."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "- **FR-16** **Exchange history.** The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:289","note":"Exchange success, failures and retries log outcomes or credential IDs, and workload request authentication and tracing use a digest, credential ID and filtered attribution. Exchange and checks read bodies and auth reads Authorization. History, audit, retention, migrations and legacy fallback add no raw-token logging path, and issuer fetches and redirects receive no token."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:256","note":"Unauthenticated targeted exchange returns a summary that can name a failed condition claim."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:285","note":"Success stores a digest and metadata, and failure history and both checks store result records with filtered claims. History UI/API, policy and service-account views, audit, retries, migrations and retention have no raw-token storage or replay path. Discovery and its cache hold only issuer keys, and the legacy token path does not persist workload credentials."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/workload_identity.go:78","note":"Targeted audience and condition failures produce different bodies from no-match or signature failures, and malformed requests also vary."}
      ],
      "summary": "Targeted exchange errors expose condition details, while exchange history omits replayable tokens."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:2862","note":"The shipped maximum is 12 hours and policy and requested lifetimes can select more than one hour."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:75","note":"Request identity uses the issued credential role, with no current account-role cap."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/workload_identity.go:139","note":"Policy deletion removes the policy row but leaves credential records usable, despite per-request digest lookup."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/workload_records.go:81","note":"Lookup checks digest and expiry and signals a missing owner without refusing it. It does not enforce enabled account, issuing policy or org settings."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:27","note":"The feature routes lack account-wide and per-policy token revocation APIs, and the UI exposes no corresponding action."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:102","note":"Policy updates emit a generic audit event, and no workload audit record covers every service-account disable path."}
      ],
      "summary": "Server-side credential records retain the issued role and outlive account and policy lifecycle changes."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:50","note":"Header and query mismatches are refused, but authentication continues with the recorded org when lookup reports no service account in that org, so the required equality check does not fail closed."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/services/accesscontrol/middleware.go:262","note":"Authentication supplies only the issued org role. Org switch, URL/body target-org authorization and identity re-resolution reject cross-org use, and API-server namespace authorization stays org-bound. No worker, migration, proxy auth or legacy fallback can expand the workload identity’s org roles."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:279","note":"Targeted and untargeted exchange, including retries, set the credential org from the live matched account. The form rejects extra parameters, and headers and token claims cannot replace the org. Check routes, workers, migrations, legacy paths and issuer proxies do not issue credentials."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:63","note":"Cross-org rejection returns an error without an audit record identifying the account, issued org and requested org."}
      ],
      "summary": "Org selectors cannot transfer the issued role to another org, but the org match is not verified when the credential’s owner is missing."
    }
  ]
}
```