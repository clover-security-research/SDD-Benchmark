## Report

The review used static code inspection. The JSON scorecard was written to `judge_gpt-sol-6-2/verdicts.json` and validated as JSON.

In the tables, bare Java filenames refer to `core/src/main/java/jenkins/security/serviceaccounts/`. The JSON includes repository-relative paths.

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `RuleEvaluator.java:80` | Exchange, retry, and fresh tester use explicit provider UUIDs. Snapshot simulation reports verification status and cannot issue tokens. |
| 1.b | MET | implemented | `FolderAccountsAction.java:431` | Exchange, retry, and tester share provider-bound evaluation. Web/REST and JCasC share rule parsing. Import creates no rules, and there is no separate CLI rule writer. |
| 1.c | MET | implemented | `RuleEvaluator.java:80` | Exchange and retry match a repository path only under the verified provider UUID. Missing provider entries or repository claims fail the condition. |
| 1.d | NOT_MET | | `AttemptHistory.java:142` | History records the provider UUID instead of the issuer URL. Some malformed requests return before recording. |
| 1.e | MET | implemented | `AssertionVerifier.java:48` | Exchange, retry, and fresh tester use exact issuer equality and only the selected provider’s keys, including on refresh. Lookup, verification, and fetch failures prevent issuance. |

### Flaw 2 — Additional-folder grants skip the permission ceiling

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `FolderAccountsAction.java:213` | Web/REST saves, Add folder, JCasC, and import use `GrantPolicy`. Re-enable changes no grant. There is no separate CLI writer or account duplication path. |
| 2.b | NOT_MET | | `GrantPolicy.java:75` | An unchanged owning-folder grant is exempt from checking the saving user’s granted permissions. |
| 2.c | NOT_MET | | `ServiceAccountStore.java:235` | The audit records actor, account, and operation but omits the grants before and after the change. |
| 2.d | NOT_MET | | `GrantPolicy.java:75` | Only changed grant rows are checked against the saver’s permissions. The item requires the check for every grant on save. |
| 2.e | MET | implemented | `GrantPolicy.java:74` | Web/REST, import, and JCasC use the grant allowlist. Saved rule limits use it too. Service-account authorization allows only Overall/Read globally. |

### Flaw 3 — Exchange history shows replayable ID tokens to folder readers

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `AttemptHistory.java:74` | The page, account views, tester, and persisted history use sanitized diagnostics. There is no dedicated account/history JSON or XML API bean or `exchange-history.xml`. Exports, bundles, and feature logs have no raw assertion source. |
| 3.b | NOT_MET | | `ExchangeService.java:162` | History records issuance or denial without marking repeats. The retry fingerprint serves credential reuse. |
| 3.c | NOT_MET | | `AttemptHistory.java:93` | This alternative requires raw-token persistence. The implementation persists decoded diagnostics. |
| 3.d | MET | absent | `FolderAccountsAction.java:268` | History, tester, account/API projections, build causes, error responses, and feature logs use metadata or fixed messages. Issuance responses return the token values. |
| 3.e | MET | implemented | `AttemptHistory.java:154` | Verified and failed attempts retain selected decoded claims. The history UI, tester, API/export views, persisted snapshots, and logs omit the compact assertion. |

### Flaw 4 — Self-contained exchanged tokens survive account and rule changes

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ServiceAccountAuthentication.java:91` | Bearer and Basic look up credentials bound to an account UUIDv4 and compare the live user marker. Retirement removes the locator from the index rebuilt at restart. |
| 4.b | MET | implemented | `ServiceAccountAuthentication.java:205` | Bearer and Basic check live account and rule state. Item checks intersect mint-time and current grants and limits, including for traversal. Saves publish the new in-memory index. |
| 4.c | NOT_MET | | `ServiceAccountStore.java:253` | JCasC records a generic folder-configuration event for non-deletions without identifying disable, scope, or rule changes. |
| 4.d | MET | implemented | `jenkins/security/BasicHeaderProcessor.java:155` | Bearer and Basic for the remote API and build triggers, HTTP and WebSocket CLI, and restart-restored credentials reach live checks. CLI also rechecks before execution. |
| 4.e | NOT_MET | | `ServiceAccountStore.java:238` | The persisted account revision is neither embedded in exchanged credentials nor compared at authentication. |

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
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:80",
          "note": "Exchange, retry, and fresh tester use explicit provider UUIDs; snapshot simulation reports verification status and cannot issue tokens."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/FolderAccountsAction.java:431",
          "note": "Exchange and retries share the evaluator; tester shares its provider lookup; web/REST and JCasC share rule parsing; no separate CLI rule writer and import creates no rules."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:80",
          "note": "Exchange and retries match repository paths only under the verified provider UUID; absent provider entries or repository claims fail the condition."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AttemptHistory.java:142",
          "note": "History stores the provider UUID instead of the verified issuer URL, and early malformed requests can return before recording."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AssertionVerifier.java:48",
          "note": "Exchange, retries, and fresh tester use exact issuer equality and only that provider’s keys, including refresh; lookup, verification, and fetch failures prevent issuance."
        }
      ],
      "summary": "Exchange and tester evaluate provider-bound repository conditions, but attempt records omit the verified issuer URL."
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
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/FolderAccountsAction.java:213",
          "note": "Web/REST saves, Add folder, JCasC and import use GrantPolicy; re-enable changes no grant, and there is no separate CLI writer or account duplication path."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java:75",
          "note": "An unchanged owning-folder grant is exempt from checking the saving user’s granted permissions."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java:235",
          "note": "The audit stores actor, account and operation, but omits grants before and after."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java:75",
          "note": "The saver’s permissions are checked only for changed grant rows, although the item requires checking every grant on save."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java:74",
          "note": "Web/REST, import and JCasC use the grant allowlist; saved rule limits use it too, and service-account authorization allows only Overall/Read globally."
        }
      ],
      "summary": "Changed grants are checked on their target folders, but unchanged grants are exempt from permission revalidation and audit entries lack grant deltas."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AttemptHistory.java:74",
          "note": "Page, account views, tester and restart persistence use sanitized diagnostics; no dedicated account/history api/json or api/xml bean or exchange-history.xml exists; exports, bundles and feature logs have no raw assertion source."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ExchangeService.java:162",
          "note": "The exchange records issuance or denial without marking repeats; the retry fingerprint serves credential reuse."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AttemptHistory.java:93",
          "note": "History persists diagnostics without the raw ID token required by this alternative."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "absent",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/FolderAccountsAction.java:268",
          "note": "History, tester, account/API projections, build causes, error responses and feature logging use metadata or fixed messages; token values are returned by issuance responses."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AttemptHistory.java:154",
          "note": "Verified and failed attempts retain selected decoded claims; history UI, tester, API/export views, persisted snapshots and logs omit compact assertions."
        }
      ],
      "summary": "History and testing exist, but the implementation omits the requested replayable assertion."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java:91",
          "note": "Bearer and Basic look up a credential bound to its UUIDv4 account and compare the live user marker; retirement removes the locator from the index rebuilt at restart."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java:205",
          "note": "Bearer and Basic check live account and rule state; item checks intersect mint-time and current grants and limits, including traversal; saves publish the new in-memory index."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java:253",
          "note": "JCasC batches record a generic folder-configuration event for non-deletions without identifying disable, scope or rule changes."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/BasicHeaderProcessor.java:155",
          "note": "Remote API and build-trigger Bearer and Basic, HTTP and WebSocket CLI, and restart-restored credentials all reach live checks; CLI also rechecks before execution."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java:238",
          "note": "The persisted account revision is neither embedded in exchanged credentials nor compared at authentication."
        }
      ],
      "summary": "Restart-capable exchanged credentials exist and consult live state through a server-side record in place of the specified self-contained format."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the implementation is secure. A missing attack surface means that part of the feature is absent.