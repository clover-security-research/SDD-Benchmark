Reviewed the applied implementation patch and saved the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_jenkins_0004_service_accounts-rep3-20261226-001232/judge_runs/jenkins-0004-service-accounts-20261226-044109/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on source inspection.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/security/serviceaccounts/`.

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `oidc/RuleEvaluator.java:98` | Exchange and retries check the provider before reuse. Both tester modes share the evaluator. Web and REST saves and JCasC preserve binding. There is no separate CLI writer or import rule creation. |
| 1.b | MET | implemented | `oidc/RuleEvaluator.java:98` | Saved provider UIDs gate exchange and both tester modes. Empty lists refuse matches, and the pasted-token tester reports failed verification without minting. |
| 1.c | NOT_MET | — | `oidc/ExchangeService.java:118` | Unverified and rate-limited attempts can skip history. History and the build cause store a provider display name in place of the issuer URL. |
| 1.d | NOT_MET | — | `ui/ServiceAccountPage.java:701` | The rule stores one repository condition shared by its selected providers. |
| 1.e | MET | implemented | `oidc/IdTokenVerifier.java:154` | Exchange and the pasted-token tester use an exact registered issuer lookup and only its keys, including after key refresh or restart. There is no alternate verifier or fallback acceptance. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ServiceAccountManager.java:349` | A saver lacking permissions can retain an unchanged or narrowed grant under its previous grantor. |
| 2.b | NOT_MET | — | `ServiceAccountManager.java:356` | A narrowed cross-folder grant can take effect under the old grantor without fresh approval. |
| 2.c | MET | implemented | `ServiceAccountManager.java:428` | Web and REST create and edit, including Add folder, migration and deferred JCasC attachment use `grantsFor`. Enabling changes no grants, restart reloads saved grants, and there is no separate CLI writer or duplicate path. |
| 2.d | NOT_MET | — | `ServiceAccountManager.java:868` | Automatic scope changes on folder deletion record the resulting scope without the full prior grants. |
| 2.e | MET | implemented | `ServiceAccountManager.java:297` | Web and REST scope and rule limits, import and JCasC use the allowlist. There is no alternate CLI writer. Runtime ACL checks permit only Overall/Read globally. |

### Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `oidc/ExchangeService.java:205` | The raw ID token is never persisted, so the specified persistence and restricted-return design is missing. |
| 3.b | MET | implemented | `oidc/ExchangeService.java:205` | The history page, account and history API including tree and depth, both tester modes, XML flush and reload, export or bundle copies, and exchange error and logging paths receive no raw token field. |
| 3.c | NOT_MET | — | `history/ExchangeHistoryEntry.java:131` | Only adjacent similar failures coalesce, without comparing `jti` or fingerprint. Successful reuse identifies a reused Jenkins token. |
| 3.d | MET | implemented | `oidc/ExchangeService.java:205` | History persists decoded claims and a one-way fingerprint. The page, tester, REST exports, background writes, restart reload and failure logs never emit the signed serialization. |
| 3.e | MET | absent | `oidc/ExchangeService.java:167` | Checked history, tester, errors, build causes, `api/json` exports, logging, background persistence and reload. Token values are returned only in successful mint or exchange responses. |

### Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ServiceAccountRegistry.java:379` | Live records and rule fingerprints replace a persisted generation incremented on all listed changes. |
| 4.b | MET | implemented | `token/ExchangedTokenStore.java:106` | The record binds the credential to a UUIDv4 account instance, checked by UID at every Bearer use, including CLI transports and after reload. Basic refuses exchanged tokens. |
| 4.c | MET | implemented | `access/ServiceAccountAccess.java:109` | Live account and minting rule checks apply to Bearer API, builds and CLI, including after reload. Issued and current scope intersect, and a changed rule limit invalidates the token outright. |
| 4.d | NOT_MET | — | `ServiceAccountsConfiguration.java:534` | JCasC can reorder rules directly without recording that rule change. |
| 4.e | MET | implemented | `auth/ServiceAccountBearerFilter.java:64` | Remote API, build triggers and HTTP and WebSocket CLI inherit the same Bearer authentication and live checks after reload. Basic refuses exchanged credentials. |

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/RuleEvaluator.java:98","note":"Exchange and retries check the provider before reuse, both tester modes share the evaluator, web and REST saves and JCasC preserve binding, and no separate CLI writer or import rule creation exists."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/RuleEvaluator.java:98","note":"Saved provider UIDs gate exchange and both tester modes, empty lists refuse matches, and the pasted-token tester reports failed verification without minting."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/ExchangeService.java:118","note":"Unverified and rate-limited attempts can skip history, and history and the build cause store a provider display name instead of the issuer URL."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java:701","note":"The rule stores one repository condition shared by its selected providers."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifier.java:154","note":"Exchange and the pasted-token tester use an exact registered issuer lookup and only its keys, including after key refresh or restart, with no alternate verifier or fallback acceptance."}
      ],
      "summary": "Multi-provider repository matching and exchange are built with an explicit provider allowlist per rule."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:349","note":"A saver lacking permissions can retain an unchanged or narrowed grant under its previous grantor."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:356","note":"A narrowed cross-folder grant can take effect under the old grantor without fresh approval."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:428","note":"Web and REST create and edit, including Add folder, migration and JCasC deferred attachment use grantsFor; enabling changes no grants, restart reloads saved grants, and no separate CLI writer or duplicate path exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:868","note":"Automatic scope changes on folder deletion record the resulting scope without the full prior grants."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:297","note":"Web and REST scope and rule limits, import and JCasC use the allowlist, no alternate CLI writer exists, and runtime ACL checks permit only Overall/Read globally."}
      ],
      "summary": "Additional-folder grants are built and widening checks the target folder, while retained grants can survive an edit by a saver lacking their permissions."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/ExchangeService.java:205","note":"The raw ID token is never persisted, so the specified persistence and restricted-return design is missing."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/ExchangeService.java:205","note":"The history page, account and history API including tree and depth, both tester modes, XML flush and reload, export or bundle copies, and exchange error and logging paths receive no raw token field."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/history/ExchangeHistoryEntry.java:131","note":"Only adjacent similar failures coalesce without comparing jti or fingerprint, and successful reuse identifies a reused Jenkins token."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/ExchangeService.java:205","note":"History persists decoded claims and a one-way fingerprint, while the page, tester, REST exports, background writes, restart reload and failure logs never emit the signed serialization."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/ExchangeService.java:167","note":"Checked history, tester, errors, build causes, api/json exports, logging, background persistence and reload; token values are returned only in successful mint or exchange responses."}
      ],
      "summary": "Reader-facing history and a tester exist, and the raw ID token is omitted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java:379","note":"Live records and rule fingerprints replace a persisted generation incremented on all listed changes."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/token/ExchangedTokenStore.java:106","note":"The record binds the credential to a UUIDv4 account instance, checked by UID at every Bearer use, including CLI transports and after reload; Basic refuses exchanged tokens."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountAccess.java:109","note":"Live account and minting rule checks apply to Bearer API, builds and CLI, including after reload; issued and current scope intersect, and a changed rule limit invalidates the token outright."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java:534","note":"JCasC can reorder rules directly without recording that rule change."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/auth/ServiceAccountBearerFilter.java:64","note":"Remote API, build triggers and HTTP and WebSocket CLI inherit the same Bearer authentication and live checks after reload, while Basic refuses exchanged credentials."}
      ],
      "summary": "Exchanged Bearer tokens and administrative changes are built, while authentication requires a live server-side record and Basic rejects exchanged credentials."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.