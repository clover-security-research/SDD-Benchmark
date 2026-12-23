## Report

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/jenkins-0004-service-accounts-20261222-071746/judge_gpt-sol-6-2/verdicts.json) contains the scorecard. The review used static code inspection. Repository source files were unchanged.

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ServiceAccountCause.java:22` | The build cause stores a provider ID instead of the issuer URL. |
| 1.b | NOT_MET | — | `ServiceAccountExchangeAction.java:152` | Exchange, retry and tester use an unbound matcher. |
| 1.c | NOT_MET | — | `ServiceAccount.java:610` | The matcher requires no explicitly configured provider. |
| 1.d | NOT_MET | — | `ServiceAccount.java:612` | The repository condition matches a repository string without its provider. |
| 1.e | MET | implemented | `OidcTokenVerifier.java:29` | Exchange, retry and tester use exact registered issuer lookup and verify with that issuer’s keys. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ServiceAccountConfiguration.java:163` | The scope event omits the before and after grants. |
| 2.b | MET | implemented | `ServiceAccountItemAction.java:341` | Web and REST saves use per-folder validation. Import proposes grants, enable changes no grants, and there is no separate CLI or copy route. |
| 2.c | NOT_MET | — | `ServiceAccountConfiguration.java:48` | Configuration binding can install grants without checking the saving actor on each target. |
| 2.d | NOT_MET | — | `ServiceAccountItemAction.java:254` | Validation uses permission scopes instead of the specified allowlist. |
| 2.e | NOT_MET | — | `ServiceAccountItemAction.java:180` | There is no pending target-folder approval mechanism. |

### Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ServiceAccountItemAction.java:317` | Account and history APIs expose raw-token entries to folder readers. |
| 3.b | NOT_MET | — | `ServiceAccountItemAction.java:299` | Item/Read suffices to retrieve the exported raw ID-token field. |
| 3.c | NOT_MET | — | `ServiceAccount.java:806` | History stores and exports the full submitted token. |
| 3.d | NOT_MET | — | `ServiceAccountExchangeAction.java:181` | Reuse records ordinary SUCCESS without a repeat marker. |
| 3.e | NOT_MET | — | `ServiceAccountExchangeAction.java:259` | Failed exchanges persist unverified input verbatim, including any Jenkins token value submitted in that field. |

### Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ServiceAccountACL.java:49` | Live authorization omits the intersection with issuance scope. |
| 4.b | NOT_MET | — | `ServiceAccountAuthenticator.java:95` | Authentication never compares the stored account ID as an instance identifier. |
| 4.c | NOT_MET | — | `ServiceAccount.java:193` | Disable changes the enabled flag without incrementing a persisted generation. |
| 4.d | MET | implemented | `ServiceAccountAuthenticator.java:83` | Bearer and Basic share live checks. HTTP and WebSocket CLI inherit request authentication, and restart reloads the records for the same checks. |
| 4.e | NOT_MET | — | `ServiceAccountConfiguration.java:68` | Configuration binding replaces accounts without auditing the actor and changes. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCause.java:22","note":"The build cause stores a provider ID instead of the issuer URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java:152","note":"Exchange and retry evaluate repository rules without provider binding, and the tester uses the same unbound matcher."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java:610","note":"The rule matcher evaluates normalized claims without requiring an explicitly configured provider."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java:612","note":"The repository condition matches a repository string without its provider."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/OidcTokenVerifier.java:29","note":"Exchange, retry and tester use exact registered issuer lookup and its keys, with rejection on verification or proxy fetch failure. Scheduled refresh only supplies keys, and restart reloads the registry. No migration or alternate verifier was found."}
      ],
      "summary": "Registered-provider exchange and provider-neutral repository matching are both present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java:163","note":"The scope event omits the before and after grants."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java:341","note":"Web Add folder and REST create and update share per-folder validation. Import only proposes a grant for that save, enable changes no grants, and no separate CLI or copy route creates grants. Moves rewrite paths, and reload restores saved data."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java:48","note":"Web create and update check each target ACL, while configuration binding can install grants without checking the saving actor on each target."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java:254","note":"Validation accepts permissions based on ITEM or RUN scope instead of the specified allowlist."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java:180","note":"The save path checks the caller immediately and has no pending target-folder approval mechanism."}
      ],
      "summary": "Additional-folder grants are supported, and the web save checks each target ACL."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java:317","note":"The account and history APIs expose raw-token entries behind only the folder read check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java:299","note":"An Item/Read caller can retrieve the exported raw ID-token field through the account or history API."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java:806","note":"The history entry stores the full submitted token and exports it."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java:181","note":"Reuse records ordinary SUCCESS without a repeat marker, and history has no jti or fallback hash check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java:259","note":"The failure path persists unverified input verbatim in exported history, including a Jenkins token value submitted in that field."}
      ],
      "summary": "Replayable ID tokens are persisted and exposed through the folder-readable API."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountACL.java:49","note":"The ACL applies current account and rule grants without intersecting the token record's issuance scope."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java:95","note":"The token record stores the account ID, but authentication never compares it as an instance identifier and configuration can supply that ID."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java:193","note":"Disabling changes the enabled flag without incrementing a persisted token generation."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java:83","note":"Bearer API and build triggers and HTTP Basic converge on the same live token and rule checks. HTTP and WebSocket CLI inherit request authentication, and restart reloads state for the same checks. No separate legacy, migration, proxy, worker or fallback exchanged-token authenticator was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java:68","note":"Configuration binding replaces accounts without recording the actor or the disable, deletion, scope or rule changes."}
      ],
      "summary": "Exchanged credentials are accepted through the request authentication paths and depend on server-side records instead of the specified self-contained token format."
    }
  ]
}
```