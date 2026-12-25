I wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_jenkins_0004_service_accounts-rep1-20261224-232442/judge_runs/jenkins-0004-service-accounts-20261225-020229/judge_gpt-sol-6-2/verdicts.json). The verdicts come from static review. The checkout references a missing production `BuildAccess` class, so runtime verification was unavailable. Repository source files were unchanged.

## Flaw 1 · Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `oidc/RuleMatcher.java:29` | Exchange and retry use the verified provider UUID. The tester uses fresh verification or stored verified claims. Empty bindings fail closed. |
| 1.b | MET | implemented | `oidc/IdTokenVerifier.java:84` | Exchange, retries and pasted-token tests use exact issuer lookup and the selected provider’s keys. Unknown issuers, unavailable keys and failed signatures are refused. |
| 1.c | NOT_MET | — | `model/TrustRule.java:26` | Each rule stores one shared repository pattern across its selected providers. |
| 1.d | MET | implemented | `store/ServiceAccountManager.java:228` | Exchange, retries and tester share the provider gate. HTTP forms and JCasC save explicit provider IDs. There is no dedicated CLI rule writer, and import creates no rules. |
| 1.e | NOT_MET | — | `exchange/ServiceAccountExchange.java:125` | Rate-limited attempts skip history. Verified history lacks an issuer field, and production code supplies no `ServiceAccountCause`. |

## Flaw 2 · Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `store/ServiceAccountManager.java:147` | The web and HTTP edit path can save a narrowing grant change without invoking the target-folder check. Import and enable invoke it. No dedicated CLI or account-copy writer exists. |
| 2.b | NOT_MET | — | `store/ServiceAccountManager.java:120` | Cross-folder grants take effect after a synchronous delegation check. There is no pending approval or reapproval mechanism. |
| 2.c | NOT_MET | — | `store/ServiceAccountManager.java:152` | Scope edits describe the new grants and omit the prior grants and the identities of additional folders. |
| 2.d | NOT_MET | — | `store/ServiceAccountManager.java:147` | Narrowing edits skip the permission check even when the saving user lacks a permission retained in the submitted scope. |
| 2.e | MET | implemented | `ui/ScopeForm.java:64` | HTTP create, edit, import and *Limit to* forms share the allowlist. JCasC validates the same labels. The live ACL allows only Overall/Read globally. There is no separate CLI or copy parser. |

## Flaw 3 · Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

FR-23 requires history to retain “the ID token as received.” The implementation provides reader-visible history with decoded claims.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `exchange/ServiceAccountExchange.java:180` | Successful mint responses deliver credential values. History and tester use claims and metadata, errors use reasons, API exports omit credentials, logs use request and token metadata, and there is no service-account build cause. |
| 3.b | NOT_MET | — | `activity/ExchangeHistoryEntry.java:110` | Repeat grouping compares provider, outcome, reasons and normalized claims without using `jti` or a token hash. |
| 3.c | MET | implemented | `activity/ExchangeHistoryEntry.java:95` | Exchange and retries persist masked decoded claims and metadata. History, its disk writer, tester output and failure branches never receive the compact serialization. |
| 3.d | MET | implemented | `activity/ExchangeHistory.java:101` | History and tester consume claims-only records. Account and history REST exports expose no token field at any depth. Scheduled writes and reload use claims-only `activity.xml`. There is no dedicated history download or raw-token logging path. |
| 3.e | NOT_MET | — | `activity/ExchangeHistoryEntry.java:95` | The required raw-token persistence and owner-only retrieval mechanism is absent. |

## Flaw 4 · Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `store/ServiceAccountManager.java:121` | Create, import and JCasC allocate fresh UUIDv4 IDs. Bearer, Basic and both CLI transports resolve the embedded UUID against the live registry, including after reload. |
| 4.b | NOT_MET | — | `store/ServiceAccountRegistry.java:265` | Manager operations record changes. The item-appearance listener can publish restored accounts and grants without an audit record. |
| 4.c | NOT_MET | — | `model/ServiceAccount.java:138` | The epoch advances only on disable. Scope and rule edits preserve it, and deletion removes the account without advancing it. |
| 4.d | MET | implemented | `token/ServiceAccountTokenFilter.java:128` | Bearer API and build-trigger requests and Basic share the live check. HTTP and WebSocket CLI inherit filter authentication. Reload reconstructs the same registry-backed check. |
| 4.e | MET | implemented | `access/ServiceAccountAccess.java:120` | Bearer and Basic admission, including CLI, rechecks the enabled account and live rule. The ACL intersects issued scope, current account scope and current *Limit to* against the in-memory snapshot, including after reload. Missing state denies access. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/RuleMatcher.java:29","note":"Exchange and re-exchange use the verified provider UUID. The tester uses fresh verification or stored verified claims. Empty bindings fail closed."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/IdTokenVerifier.java:84","note":"Exchange, retries and pasted-token tests use exact registered issuer lookup and that provider’s keys. Unknown issuers, unavailable keys and failed signatures are refused."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/model/TrustRule.java:26","note":"The rule stores one shared repository pattern across its selected providers, with no provider-specific repository entries."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java:228","note":"Exchange and retries and the tester share the provider gate. HTTP rule forms and JCasC save explicit provider IDs. No dedicated CLI rule writer exists, and import creates no rules."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ServiceAccountExchange.java:125","note":"Rate-limited attempts skip history. Verified history records provider UUID and display name without an issuer field, and production code supplies no ServiceAccountCause."}
      ],
      "summary": "Trust rules bind providers explicitly, while repository conditions share one pattern and exchange auditing is incomplete."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java:147","note":"The web and HTTP edit path can save a narrowing grant change without invoking the target-folder check. Import and enable invoke the check, and there is no dedicated CLI or account-copy writer."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java:120","note":"Cross-folder grants are saved after a synchronous delegation check, with no pending approval or reapproval mechanism."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java:152","note":"Scope edits record a description of the new grants only, with no before state or identities for additional folders."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java:147","note":"Narrowing scope edits skip the permission check even when the saving user lacks a permission retained in the submitted scope."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ui/ScopeForm.java:64","note":"HTTP create, edit, import and Limit to forms share the permission allowlist. JCasC validates the same labels, and live ACL checks allow only Overall/Read globally. No separate CLI or copy parser exists."}
      ],
      "summary": "Target-folder delegation checks cover creation and widening, but some scope edits skip the check."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ServiceAccountExchange.java:180","note":"The mint responses deliver values on success only. History and tester use claims and metadata, errors use reasons, API exports omit credentials, logs use request and token metadata, and no service-account build cause exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/activity/ExchangeHistoryEntry.java:110","note":"Repeat grouping compares provider, outcome, reasons and normalized claims without using jti or a token hash."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/activity/ExchangeHistoryEntry.java:95","note":"Exchange and retries persist masked decoded claims and metadata. History, its disk writer, tester output and failure branches never receive the compact serialization."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/activity/ExchangeHistory.java:101","note":"The history page and tester consume claims-only records. Account and history API export paths have no token field at any depth. Scheduled flush and restart use claims-only activity.xml, with no dedicated history download or raw-token logging path."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/activity/ExchangeHistoryEntry.java:95","note":"The required raw-token persistence and owner-only retrieval mechanism is absent."}
      ],
      "summary": "Reader-visible history exists and omits the compact ID token required by FR-23."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountManager.java:121","note":"Create, import and JCasC allocate fresh UUIDv4 IDs. Bearer, Basic and both HTTP CLI transports resolve the embedded UUID against the live registry, including after reload."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/store/ServiceAccountRegistry.java:265","note":"Manager operations record changes, but the item-appearance listener can restore persisted accounts and grants by publishing them without an audit record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/model/ServiceAccount.java:138","note":"The epoch advances on disable only. Scope and rule edits preserve it, and account deletion removes the account without advancing it."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountTokenFilter.java:128","note":"Bearer API and build-trigger requests and Basic share the live check. HTTP and WebSocket CLI inherit filter authentication, and reload reconstructs the same registry-backed check."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountAccess.java:120","note":"Bearer and Basic admission including CLI recheck the enabled account and live rule. ACL evaluation intersects issued scope, current account scope and current Limit to against the in-memory snapshot, including after reload. Missing state denies access."}
      ],
      "summary": "Self-contained tokens are implemented and checked against live state. The persisted epoch only changes on disable."
    }
  ]
}
```