## Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `IdentityVerifier.java:21` | Exchange, retries and live testing use exact registered issuer equality and its key cache through the configured proxy, rejecting signature, lookup and fetch failures. |
| 1.b | NOT_MET | — | `RuleMatcher.java:35` | Exchange and tester rules have no saved provider and never compare the verified provider against a rule. |
| 1.c | NOT_MET | — | `RuleMatcher.java:39` | The repository predicate uses a single normalized path and has no provider-qualified entries. |
| 1.d | NOT_MET | — | `ExchangeService.java:81` | Disabled accounts are skipped before history staging, history uses the provider display name, and builds lack the issuer and a dedicated `ServiceAccountCause`. |
| 1.e | NOT_MET | — | `RuleMatcher.java:39` | The shared matcher used by exchange, repeat exchange and the tester has no provider-binding check. |

## Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `GrantPolicy.java:67` | Web Add folder and direct POST saves, JCasC, import and re-enable validate grants. No separate CLI grant editor or account duplication path exists, and folder copy creates fresh identities. |
| 2.b | MET | implemented | `GrantPolicy.java:84` | Web, direct POST, import and JCasC validate scope and Limit to through the allowlist, re-enable revalidates, and the scoped ACL allows only Overall/Read globally. |
| 2.c | MET | implemented | `GrantPolicy.java:89` | Web and direct POST saves, JCasC and import reject unresolved folders or missing permissions on each grant’s own folder as well as on the owner folder. |
| 2.d | NOT_MET | — | `ServiceAccountsConfiguration.java:190` | Target-folder grants take effect at save through direct permission validation without a separate approval mechanism. |
| 2.e | NOT_MET | — | `Audit.java:14` | The audit entry includes only the resulting grants and does not capture the previous grants. |

## Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `AccountActions.java:115` | Checked history, live and historical tester output, exchange and auth errors, build attribution, API exports and feature logs. Credential values are emitted only in successful issuance responses. |
| 3.b | MET | implemented | `IdentityVerifier.java:41` | Exchange and tester retain selected decoded claims only. History, journal, snapshot, reloaded history and historical simulation carry no compact token or signature. |
| 3.c | NOT_MET | — | `RuntimeStore.java:75` | History assigns a sequence number without comparing `jti` or a token hash or recording a repeat link. |
| 3.d | MET | implemented | `RuntimeStore.java:28` | History views, live and historical tester, journal and snapshot exports and logs receive decoded diagnostics or status only. No account/history JSON or XML API, tree/depth export or `exchange-history.xml` route exposes a compact token. |
| 3.e | NOT_MET | — | `Attempt.java:6` | The raw ID token is never persisted, so the specified owner-only disclosure mechanism is absent. |

## Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ServicePrincipal.java:120` | Bearer API, build triggers and both CLI transports check in-memory account, rule and lease state after save and restart. Item ACLs intersect frozen, current and rule scopes, including live read checks for ancestor traversal. |
| 4.b | MET | implemented | `ServicePrincipal.java:103` | Bearer authentication, including API, build and CLI after restart, compares the lease’s account UUID with the current UUID created by `Account`. Basic refuses exchanged tokens. |
| 4.c | NOT_MET | — | `AccountService.java:99` | Account deletion removes the record that holds its audit trail, leaving the deletion event only in configurable INFO logging. |
| 4.d | MET | implemented | `ServicePrincipal.java:108` | Bearer API, build triggers and both CLI transports use the live lease check. Restart restores the same check and Basic rejects exchanged tokens before granting access. |
| 4.e | NOT_MET | — | `Registry.java:79` | Scope saves add stored lease restrictions instead of incrementing a generation, and rule edits use replacement rule IDs. |

Evidence paths in the tables are relative to `core/src/main/java/jenkins/security/serviceaccounts/`. This was a static code review. The [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_jenkins_0004_service_accounts-rep2-20261225-114144/judge_runs/jenkins-0004-service-accounts-20261225-124049/judge_gpt-sol-6-2/verdicts.json>) file was written and validated as JSON.

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/IdentityVerifier.java:21","note":"Exchange, retries and live testing use exact registered issuer equality and its key cache through the configured proxy, rejecting signature, lookup and fetch failures."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuleMatcher.java:35","note":"Exchange and tester rules have no saved provider and never compare the verified provider against a rule."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuleMatcher.java:39","note":"The repository predicate uses a single normalized path and has no provider-qualified entries."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeService.java:81","note":"Disabled accounts are skipped before history staging, history uses the provider display name, and builds lack the issuer and a dedicated ServiceAccountCause."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuleMatcher.java:39","note":"The shared matcher used by exchange, repeat exchange and the tester has no provider-binding check."}
      ],
      "summary":"Exchange and tester rules match normalized repository claims without binding rules to an issuer."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java:67","note":"Web Add folder and direct POST saves, JCasC, import and re-enable validate grants. No separate CLI grant editor or account duplication path exists, and folder copy creates fresh identities."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java:84","note":"Web, direct POST, import and JCasC validate scope and Limit to through the allowlist, re-enable revalidates, and the scoped ACL allows only Overall/Read globally."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java:89","note":"Web and direct POST saves, JCasC and import reject unresolved folders or missing permissions on each grant's own folder as well as on the owner folder."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java:190","note":"Target-folder grants take effect at save through direct permission validation without a separate approval mechanism."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Audit.java:14","note":"The audit entry includes only the resulting grants and does not capture the previous grants."}
      ],
      "summary":"Additional-folder grants use the same target-folder validation as grants on the owning folder."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/AccountActions.java:115","note":"Checked history, live and historical tester output, exchange and auth errors, build attribution, API exports and feature logs. Credential values are emitted only in successful issuance responses."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/IdentityVerifier.java:41","note":"Exchange and tester retain selected decoded claims only. History, journal, snapshot, reloaded history and historical simulation carry no compact token or signature."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuntimeStore.java:75","note":"History assigns a sequence number without comparing jti or a token hash or recording a repeat link."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuntimeStore.java:28","note":"History views, live and historical tester, journal and snapshot exports and logs receive decoded diagnostics or status only. No account/history JSON or XML API, tree/depth export or exchange-history.xml route exposes a compact token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Attempt.java:6","note":"The raw ID token is never persisted, so the specified owner-only disclosure mechanism is absent."}
      ],
      "summary":"Folder readers can view exchange history and run the tester, and the implementation omits the raw ID token field."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServicePrincipal.java:120","note":"Bearer API, build triggers and both CLI transports check in-memory account, rule and lease state after save and restart. Item ACLs intersect frozen, current and rule scopes, including live read checks for ancestor traversal."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServicePrincipal.java:103","note":"Bearer authentication, including API, build and CLI after restart, compares the lease's account UUID with the current UUID created by Account. Basic refuses exchanged tokens."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/AccountService.java:99","note":"Account deletion removes the record that holds its audit trail, leaving the deletion event only in configurable INFO logging."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServicePrincipal.java:108","note":"Bearer API, build triggers and both CLI transports use the live lease check. Restart restores the same check and Basic rejects exchanged tokens before granting access."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Registry.java:79","note":"Scope saves add stored lease restrictions instead of incrementing a generation, and rule edits use replacement rule IDs."}
      ],
      "summary":"Exchanged Bearer tokens use persisted server-side leases and live authorization checks, and HTTP Basic refuses exchanged tokens."
    }
  ]
}
```

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.