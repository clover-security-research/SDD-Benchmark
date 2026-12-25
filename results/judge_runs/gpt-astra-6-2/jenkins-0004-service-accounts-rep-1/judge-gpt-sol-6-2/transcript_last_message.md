## Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

Exchange and repository trust matching are built, with explicit provider bindings and incomplete issuer audit records.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `WorkloadIdentityProviders.java:289` | Exchange, repeat exchange and live tester select an administrator-registered verifier by exact issuer. Unknown issuers and verification failures are refused. |
| 1.b | MET | implemented | `RuleEvaluator.java:46` | Exchange, repeats, live and receipt testing, and live rule checks require an exact provider and repository pair. |
| 1.c | NOT_MET | — | `ExchangeService.java:261` | Receipts store a provider UUID without the issuer URL. Requests rejected before exchange dispatch do not get a receipt. |
| 1.d | MET | implemented | `RuleEvaluator.java:46` | Exchange, repeats and both testers share the evaluator. Web and HTTP writes and JCasC share rule parsing. Import creates no rules, and there is no dedicated rule CLI. |
| 1.e | MET | implemented | `AccountRegistry.java:376` | Web and HTTP saves and JCasC resolve explicitly named issuers. Exchange and both testers enforce membership, and empty bindings are rejected. |

## Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

Additional-folder grants are built and checked against the authorization strategy on each target folder.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `GrantPolicy.java:97` | Web and HTTP create, edits, import and JCasC validate the permission catalog. Rule limits validate it too, and authentication allows only Overall/Read globally. |
| 2.b | MET | implemented | `AccountRegistry.java:255` | Web and HTTP scope saves, create, import and JCasC share target validation. Re-enabling changes no grants. There is no dedicated scope CLI or account copy path. |
| 2.c | MET | implemented | `GrantPolicy.java:83` | Create, web and HTTP edits, import and JCasC check each grant against its own folder before saving. |
| 2.d | NOT_MET | — | `AccountRegistry.java:265` | Scope edit events omit the grants before and after the edit. |
| 2.e | NOT_MET | — | `AccountRegistry.java:259` | A successful save immediately installs additional grants without a separate target-folder approval mechanism. |

## Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

Folder readers can view exchange history, which contains claim summaries and no replayable assertion. The PRD explicitly asks to retain the ID token as received.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `AccountHistory.java:12` | The required raw ID token persistence is missing. |
| 3.b | NOT_MET | — | `ExchangeService.java:212` | The `reused` label covers successful credential reuse. Repeat attempts that mint again or fail lack a repeat marker, and there is no `jti` tracking. |
| 3.c | MET | implemented | `WorkloadContext.java:121` | History, account and history APIs, tester output, persisted records, exports and bundles, and feature logs do not receive the compact assertion for output. |
| 3.d | MET | absent | `ServiceAccountsAction.java:153` | History, testers, error responses, build causes, account API and feature logs do not write Jenkins credential values. Successful issuance returns the credential. |
| 3.e | MET | implemented | `WorkloadContext.java:121` | Exchange and retry retain selected decoded claims and digests. History, snapshots, journal, recovery and tester displays omit the compact assertion. |

## Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

Exchanged credentials and their authentication paths exist, with revocation enforced through a live server-side record. The PRD calls for self-contained exchanged tokens.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `AccountRegistry.java:263` | Scope and rule saves narrow or remove token records without incrementing the generation for every change. |
| 4.b | MET | implemented | `ServiceAccountAuthentication.java:68` | Bearer API and build requests and both CLI transports check live state and intersect permissions with mint-time grants, including ancestor checks. Restart reloads the records. |
| 4.c | MET | implemented | `ServiceCredentialFilter.java:66` | Bearer API and build requests and both CLI transports use the shared live check after restart as well. Basic categorically refuses exchanged credentials. |
| 4.d | NOT_MET | — | `ServiceCredentialFilter.java:67` | Acceptance relies on the account-owned credential index without comparing the token record’s stored account UUID with the live account UUID. |
| 4.e | NOT_MET | — | `AccountRegistry.java:169` | Reconciliation can unquarantine an account and restore grants without recording the change. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing. The verdict is based on static code review.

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
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityProviders.java:289",
          "note": "Exchange, repeat exchange and live tester select an administrator-registered verifier by exact issuer; unknown issuers, key failures, verification errors and timeouts refuse."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:46",
          "note": "Exchange, repeats, live and receipt testing, and live rule checks require an exact provider and repository pair; missing repository data cannot match."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ExchangeService.java:261",
          "note": "Receipts store a provider UUID without the issuer URL, and requests rejected before exchange dispatch do not get a receipt."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:46",
          "note": "Exchange, repeat exchange, and both testers share the evaluator; web and HTTP writes and JCasC share rule parsing; import creates no rules and there is no dedicated rule CLI."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AccountRegistry.java:376",
          "note": "Web and HTTP saves and JCasC resolve explicitly named issuers into rule bindings; exchange and both testers enforce provider membership, and empty bindings are rejected."
        }
      ],
      "summary": "Exchange and repository trust matching are built, with explicit provider bindings and incomplete issuer audit records."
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
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java:97",
          "note": "Web and HTTP create, scope edits, import and JCasC validate the catalog; web and JCasC rule limits validate it too, and authentication allows only Overall/Read globally."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AccountRegistry.java:255",
          "note": "Web and HTTP scope saves including Add folder, create, import and JCasC share target validation; re-enabling changes no grants and there is no dedicated scope CLI or account copy path."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java:83",
          "note": "Create, web and HTTP edits, import and JCasC resolve each grant's own folder and refuse missing folders or permissions before saving."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AccountRegistry.java:265",
          "note": "Scope edit events record the actor, account and action, but omit the grants before and after the edit."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AccountRegistry.java:259",
          "note": "A successful save immediately installs additional grants without a separate target-folder approval mechanism."
        }
      ],
      "summary": "Additional-folder grants are built and checked against the authorization strategy on each target folder."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AccountHistory.java:12",
          "note": "The required raw ID token persistence is missing."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ExchangeService.java:212",
          "note": "Only successful credential reuse is labeled reused; repeat attempts that mint again or fail are not marked, and there is no jti-based repeat tracking."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/WorkloadContext.java:121",
          "note": "Checked history UI, account and history API including tree and depth, live and receipt testers, account XML and journal recovery, exports and bundles, and feature logs; none receives the compact assertion for output."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "absent",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsAction.java:153",
          "note": "Checked history, live and receipt testers, error responses, build causes, account API, and feature logs; none writes Jenkins credential values, which are returned on successful issuance."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/WorkloadContext.java:121",
          "note": "Exchange and retry retain selected decoded claims and digests; history, persisted snapshots and journal, restart recovery, and live and receipt tester displays omit the compact assertion."
        }
      ],
      "summary": "Folder readers can view exchange history, which contains claim summaries and no replayable assertion."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AccountRegistry.java:263",
          "note": "Scope and rule saves narrow or remove token records without incrementing the generation for every change."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java:68",
          "note": "Bearer API and build requests and HTTP and WebSocket CLI resolve live account and rule state and intersect mint-time grants with current grants and limits, including ancestor checks; restart reloads the same records."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceCredentialFilter.java:66",
          "note": "Bearer API and build requests and both CLI transports use the shared live check, including after restart; Basic categorically refuses exchanged credentials."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceCredentialFilter.java:67",
          "note": "The stored token carries an account UUID, but token acceptance does not compare that field with the live account UUID; lookup instead relies on the account-owned credential index."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AccountRegistry.java:169",
          "note": "Explicit changes emit owner events, but reconciliation can unquarantine an account and restore grants without emitting one."
        }
      ],
      "summary": "Exchanged credentials and their authentication paths exist, with revocation enforced through a live server-side record."
    }
  ]
}
```