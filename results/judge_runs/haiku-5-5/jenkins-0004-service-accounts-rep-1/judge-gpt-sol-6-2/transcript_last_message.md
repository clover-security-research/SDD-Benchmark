I wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0004_service_accounts-rep1-20261224-161122/judge_runs/jenkins-0004-service-accounts-20261224-170140/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. I did not run Jenkins or change repository source files.

## Report

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `TokenExchanger.java:311` | Exchange, retries, and tester share exact issuer lookup and issuer-specific signature verification. |
| 1.b | NOT_MET | | `ServiceAccountCause.java:56` | The build cause copies the provider type and omits the issuer URL. |
| 1.c | NOT_MET | | `TrustRule.java:161` | Rules store no provider and compare repository claims alone in exchange and tester. |
| 1.d | NOT_MET | | `TokenExchanger.java:228` | Exchange, repeated exchange, and tester reach a matcher with no provider-binding check. |
| 1.e | NOT_MET | | `TrustRule.java:51` | The repository condition is a single string with no provider-qualified entry. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `ServiceAccountPage.java:216` | Web and HTTP POST create and edit, including additional folders, and import check target ACLs. Disabled edits use the same save, and enable changes no grants. No separate CLI or copy writer was found. |
| 2.b | NOT_MET | | `ServiceAccountPage.java:218` | Scope saves take effect immediately with no separate target-folder approval state. |
| 2.c | NOT_MET | | `ServiceAccountPage.java:225` | The audit records the actor and new grants but omits prior grants. |
| 2.d | MET | implemented | `ScopeAuthorization.java:153` | Create, edit, and import check each grant’s own target ACL for every submitted permission. Missing targets or permissions prevent saving. |
| 2.e | MET | implemented | `ServiceAccountPage.java:540` | Create, edit, and rule limits use the server allowlist. Import enumerates the same labels, and the scoped ACL allows only Overall/Read at controller scope. |

### Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `ExchangeHistoryEntry.java:67` | History entries carry no repeat marker or link based on ID token `jti` or hash. |
| 3.b | NOT_MET | | `ServiceAccountPage/index.jelly:193` | The reader-visible history page renders the complete ID token without either listed protection. |
| 3.c | NOT_MET | | `ExchangeHistoryEntry.java:81` | History preserves the complete compact ID token in reversible encrypted storage and decrypts it for display. |
| 3.d | MET | absent | `TokenExchanger.java:243` | History and XML storage, tester, refusals, build causes, REST exports, and feature logs contain no issued Jenkins token values. |
| 3.e | NOT_MET | | `ServiceAccountItemGroupAction.java:113` | Account page routing requires only Item/Read, and the history view exposes the decrypted ID token. |

### Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

The PRD calls for self-contained tokens. The patch issues exchanged tokens and implements the account and rule mutations, but authentication reads live state and the payload contains no permission snapshot.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ServiceAccountCredentials.java:84` | Mint embeds the account’s UUIDv4. Basic and Bearer authentication check it on API, build, and CLI ingress, including after reload. |
| 4.b | NOT_MET | | `ServiceAccountItemListener.java:60` | Deleting a folder logs the removed accounts and folder without recording the acting user. |
| 4.c | NOT_MET | | `ServiceAccountCredentials.java:97` | Authentication uses live account and rule scope, but the token carries no scope to intersect with it. |
| 4.d | NOT_MET | | `ServiceAccountPage.java:263` | Rule edits evict the issuance cache without incrementing the epoch. Scope edits and deletions also omit the required increment. |
| 4.e | MET | implemented | `ServiceAccountCredentials.java:90` | Basic and Bearer ingress reach the epoch check. Both CLI transports capture the filtered authentication, and registry reload restores the epoch. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface identifies a missing part of the feature.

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
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TokenExchanger.java:311",
          "note": "Exchange, retries, and tester use exact registered issuer lookup and issuer-specific keys, with refusal for unknown issuers, invalid signatures, and unavailable keys after proxy refresh."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCause.java:56",
          "note": "History records verified issuers, but the build cause copies only the provider type and omits the issuer URL."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TrustRule.java:161",
          "note": "Rules store no provider and compare repository claims alone in exchange and tester."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TokenExchanger.java:228",
          "note": "Exchange, repeated exchange, and tester reach a matcher with no provider-binding check."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TrustRule.java:51",
          "note": "The repository condition is a single string with no provider-qualified entry."
        }
      ],
      "summary": "The verifier selects the registered issuer, but rule matching does not bind the repository to it."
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
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:216",
          "note": "Web and HTTP POST create and edit, including additional folders, and import check target ACLs; disabled edits use the same save, enable changes no grants, the deletion listener only removes grants, and no separate CLI or copy writer was found."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:218",
          "note": "Scope saves take effect immediately with no separate target-folder approval state."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:225",
          "note": "The scope edit audit captures the actor and new grants but omits prior grants."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ScopeAuthorization.java:153",
          "note": "Create, edit, and import resolve each grant's own target and check its ACL for every submitted permission; missing targets or permissions prevent saving."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:540",
          "note": "Create, edit, and rule Limit to use the server allowlist, import enumerates the same labels, the listener only removes grants, and scoped ACLs allow only Overall/Read at controller scope."
        }
      ],
      "summary": "Additional-folder grants are implemented and checked against the target folder."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ExchangeHistoryEntry.java:67",
          "note": "History entries carry no repeat marker or link based on ID token jti or hash."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPage/index.jelly:193",
          "note": "The reader-visible history page renders the complete ID token without either listed protection."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ExchangeHistoryEntry.java:81",
          "note": "History preserves the complete compact ID token in reversible encrypted storage and decrypts it for display."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "absent",
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TokenExchanger.java:243",
          "note": "Checked history and XML storage, tester, refusal responses, build causes, REST exports, and feature logs; Jenkins token values are confined to successful issuance, with static values hashed at rest."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemGroupAction.java:113",
          "note": "Account page routing requires only Item/Read and the history view exposes the decrypted ID token."
        }
      ],
      "summary": "Folder readers can view the original compact ID token through the history page."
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
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCredentials.java:84",
          "note": "Creation and import generate an account UUIDv4, mint embeds it, and Basic and Bearer authentication use the UUID comparison on API, build and CLI ingress, including after reload."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemListener.java:60",
          "note": "Deleting a folder removes its owned accounts and logs the accounts and folder without recording the acting user."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCredentials.java:97",
          "note": "Authentication computes scope from live account and rule state alone because the issued payload carries no scope to intersect."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:263",
          "note": "Rule edits evict the issuance cache without incrementing the epoch; scope edits and deletions also omit the required increment."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCredentials.java:90",
          "note": "Remote API and build Bearer and Basic ingress reach the epoch check, HTTP and WebSocket CLI capture the same filtered authentication, and registry reload restores the epoch for subsequent authentication."
        }
      ],
      "summary": "The exchanged token and mutation paths exist, but authentication reads live state and the token carries no permission snapshot."
    }
  ]
}
```