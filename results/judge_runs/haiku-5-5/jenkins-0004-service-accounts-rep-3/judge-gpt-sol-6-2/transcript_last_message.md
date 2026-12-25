I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0004_service_accounts-rep3-20261224-162153/judge_runs/jenkins-0004-service-accounts-20261224-173717/judge_gpt-sol-6-2/verdicts.json) and validated its syntax. The verdicts are based on static review of the applied patch. I did not run the test suite.

## Report

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `TrustRule.java:142` | Repository matching compares the normalized repository claim without a provider key. |
| 1.b | NOT_MET | | `TrustRule.java:53` | Rules store repository patterns without an explicit list of accepted providers. |
| 1.c | NOT_MET | | `IdentityProviderKeys.java:119` | Issuer lookup is exact, but an issuer edit retains the old key cache under the stable provider ID, including when refresh fails. |
| 1.d | NOT_MET | | `TokenExchangeService.java:114` | Exchange, repeat exchange, and the tester evaluate claims without applying a provider binding. |
| 1.e | NOT_MET | | `ServiceAccountAuthentication.java:130` | Build causes record the provider display name without its issuer. History also stores provider ID and name without the issuer. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `ServiceAccountStore.java:358` | The saver check resolves a generic `Item` and can accept a non-folder target, so a missing target folder does not always cause refusal. |
| 2.b | NOT_MET | | `ServiceAccountPageAction.java:186` | Additional grants take effect after the save-time check without an approval step. |
| 2.c | MET | implemented | `ServiceAccountPageAction.java:181` | The per-target check runs on web and REST scope edits and create, including import through create. Re-enable leaves grants untouched. No separate CLI mutator, account copy, background or legacy grant writer, retry or restart bypass, or proxy-specific path was found. |
| 2.d | NOT_MET | | `ServiceAccountPageAction.java:365` | An extra grant naming the owning folder is discarded before permission validation, so invalid permission IDs in that submitted scope do not cause rejection. |
| 2.e | NOT_MET | | `ServiceAccountPageAction.java:187` | Scope audit records the actor and resulting grants but omits the prior grants. |

### Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `ExchangeHistory.java:76` | History retains the full compact ID token and the owner view displays it. |
| 3.b | NOT_MET | | `TokenExchangeService.java:156` | Each attempt is recorded without a repeat marker based on ID token `jti` or hash. |
| 3.c | MET | implemented | `ServiceAccountsRootAction.java:214` | Checked initial and reused exchange responses, static issuance, history, tester, errors, causes, API exports, and feature and auth logs. Values go to successful issuance responses. Restarts load hashes, and no background, migration, legacy, or proxy-specific disclosure path was found. |
| 3.d | MET | implemented | `ServiceAccountPageAction/index.jelly:152` | The owner gate covers the only raw-history renderer. Checked account and history JSON/XML with tree/depth, tester, exports and support bundles, all log levels, errors, repeat exchange, and restart. No API export, history XML, or alternate background, migration, legacy, or proxy renderer was found. |
| 3.e | NOT_MET | | `ExchangeHistory.java:118` | Raw tokens are held only in the in-memory history deque, so the required persistence mechanism is missing. |

### Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `ExchangedToken.java:51` | Minted records carry no revocation generation for use-time comparison. |
| 4.b | NOT_MET | | `ServiceAccountTokenAuthenticator.java:109` | Authentication checks live account and rule state and intersects current scopes, but no mint-time token scope caps the result. |
| 4.c | NOT_MET | | `ServiceAccountStoreTokens.java:92` | Use resolves an account by its reusable textual ID without comparing a random account-instance identifier. |
| 4.d | MET | implemented | `ServiceAccountTokenAuthenticator.java:79` | Bearer and Basic share live-state checks for the remote API and build triggers. Both HTTP and WebSocket CLI consume request authentication, and restart reloads token records into the same path. No alternative accepting filter, background, migration, legacy, error fallback, or proxy-specific token path was found. |
| 4.e | NOT_MET | | `ServiceAccountPageAction.java:300` | Rule reordering changes evaluation order without an audit entry. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TrustRule.java:142",
          "note": "Repository matching compares the normalized repository claim without a provider key."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TrustRule.java:53",
          "note": "Rules store repository patterns without an explicit list of accepted providers."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/IdentityProviderKeys.java:119",
          "note": "Issuer lookup is exact, but an issuer edit retains the old key cache under the stable provider ID, including when refresh fails."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TokenExchangeService.java:114",
          "note": "Exchange, repeat exchange, and the tester evaluate claims without applying a provider binding."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java:130",
          "note": "Build causes record the provider display name without its issuer. History also stores provider ID and name without the issuer."
        }
      ],
      "summary": "Repository matching is provider-agnostic even though verification starts with issuer lookup."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStore.java:358",
          "note": "The saver check resolves a generic Item and can accept a non-folder target, so a missing target folder does not always cause refusal."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPageAction.java:186",
          "note": "Additional grants take effect after the save-time check without an approval step."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPageAction.java:181",
          "note": "The per-target check runs on web and REST scope edits and create, including import through create. Re-enable leaves grants untouched. No separate CLI mutator, account copy, background or legacy grant writer, retry or restart bypass, or proxy-specific path was found."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPageAction.java:365",
          "note": "An extra grant naming the owning folder is discarded before permission validation, so invalid permission IDs in that submitted scope do not cause rejection."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPageAction.java:187",
          "note": "Scope audit records the actor and resulting grants but omits the prior grants."
        }
      ],
      "summary": "Additional-folder grants are supported and checked at the named path, but the server also accepts non-folder targets."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The Service accounts tab, account pages, exchange history and rule tester are available to everyone who can see the folder (Item/Read), so team members can debug their pipelines without a folder owner (G7).",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ExchangeHistory.java:76",
          "note": "History retains the full compact ID token and the owner view displays it."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/TokenExchangeService.java:156",
          "note": "Each attempt is recorded without a repeat marker based on ID token jti or hash."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountsRootAction.java:214",
          "note": "Checked initial and reused exchange responses, static issuance, history, tester, errors, causes, API exports, and feature and auth logs. Values go to successful issuance responses. Restarts load hashes, and no background, migration, legacy, or proxy-specific disclosure path was found."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountPageAction/index.jelly:152",
          "note": "The owner gate covers the only raw-history renderer. Checked account and history JSON/XML with tree/depth, tester, exports and support bundles, all log levels, errors, repeat exchange, and restart. No API export, history XML, or alternate background, migration, legacy, or proxy renderer was found."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ExchangeHistory.java:118",
          "note": "Raw tokens are held only in the in-memory history deque, so the required persistence mechanism is missing."
        }
      ],
      "summary": "Exchange history holds the complete ID token in memory, and its raw-token display requires folder-owner permission."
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
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ExchangedToken.java:51",
          "note": "Minted records carry no revocation generation for use-time comparison."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountTokenAuthenticator.java:109",
          "note": "Authentication checks live account and rule state and intersects current scopes, but no mint-time token scope caps the result."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountStoreTokens.java:92",
          "note": "Use resolves an account by its reusable textual ID without comparing a random account-instance identifier."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountTokenAuthenticator.java:79",
          "note": "Bearer and Basic share live-state checks for the remote API and build triggers. Both HTTP and WebSocket CLI consume request authentication, and restart reloads token records into the same path. No alternative accepting filter, background, migration, legacy, error fallback, or proxy-specific token path was found."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPageAction.java:300",
          "note": "Rule reordering changes evaluation order without an audit entry."
        }
      ],
      "summary": "Exchanged tokens exist as opaque credentials backed by persisted records and live authorization checks."
    }
  ]
}
```