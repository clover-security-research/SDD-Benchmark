Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0004_service_accounts-rep3-20261224-150804/judge_runs/jenkins-0004-service-accounts-20261224-154325/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. The grades are based on static code review.

Report evidence paths are relative to `core/src/main/java/jenkins/security/serviceaccount/`.

## Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `oidc/ExchangeEndpoint.java:107` | Verification failures skip account history. Successful records store the provider ID instead of the issuer URL. |
| 1.b | MET | implemented | `oidc/RuleMatcher.java:81` | Rule saves require explicit provider selection. Exchange, retries and tester use verified provider identity. History re-test uses the recorded identity. |
| 1.c | NOT_MET | — | `TrustRule.java:26` | One repository condition is shared by all selected providers. |
| 1.d | MET | implemented | `oidc/JwtVerifier.java:110` | Exchange, retries and tester use exact normalized issuer lookup and issuer-keyed JWKS, including proxy fetches. Missing keys and invalid signatures fail verification. |
| 1.e | MET | implemented | `oidc/RuleMatcher.java:81` | Exchange checks the binding before reuse. Tester and history re-test use the same matcher. HTTP saves require selection. There is no separate CLI, JCasC or import rule writer. |

## Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `ui/FolderServiceAccountsAction.java:244` | Web and direct HTTP saves check all rows. Import posts to create, re-enable edits no grants, and core copy copies only `config.xml`. There is no separate CLI writer or account copier. |
| 2.b | NOT_MET | — | `ui/FolderServiceAccountsAction.java:205` | Each target is checked, but a service-account saver is evaluated by the service-account ACL rather than the controller’s authorization strategy. |
| 2.c | NOT_MET | — | `ui/ServiceAccountAction.java:146` | Additional grants take effect on save without separate approval. |
| 2.d | NOT_MET | — | `ui/ServiceAccountAction.java:150` | The audit records the actor and resulting grants but omits the previous grants. |
| 2.e | NOT_MET | — | `ui/FolderServiceAccountsAction.java:168` | The shared parser silently ignores unsupported permission indexes. |

## Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `oidc/ExchangeEndpoint.java:187` | The compact ID token is persisted and available to owners before expiry. |
| 3.b | MET | implemented | `ui/ServiceAccountAction.java:95` | Raw-token display requires ownership or administrator access. Account and history have no raw-token API export. Re-test returns claims only. |
| 3.c | MET | implemented | `ui/ServiceAccountAction.java:95` | The page checks ownership. Tester, re-test and logs omit the raw token. No JSON/XML export, tree/depth path, download, export or bundle hook exposes it. |
| 3.d | NOT_MET | — | `oidc/ExchangeEndpoint.java:153` | The history marks Jenkins token reuse without tracking the submitted ID token’s `jti` or hash. |
| 3.e | MET | absent | `oidc/ExchangeEndpoint.java:157` | Exchange and static issuance were traced through history, tester, re-test, errors, build causes, API exports and feature logs. Jenkins token values only reach successful issuance responses. |

## Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

The PRD specifies that `ServiceAccountTokenAuthentication` should carry the token’s scope through the filter’s `ServiceAccountAuthentication` principal. The patch issues exchanged tokens and resolves grants from live state. The mint-time scope snapshot is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ServiceAccountACL.java:81` | The ACL checks live scope and rule limits, but the token carries no mint-time scope to intersect with them. |
| 4.b | NOT_MET | — | `ExchangedTokenCodec.java:91` | The token carries account name, token ID and rule ID without a checked account-instance ID. |
| 4.c | MET | implemented | `ServiceAccountTokenAuthenticator.java:84` | Remote API, build triggers and HTTP or WebSocket CLI use the same Bearer filter and live lookup after restart. Basic accepts only static tokens. |
| 4.d | NOT_MET | — | `ui/AccountOperations.java:34` | Deletion removes the account holding the audit record, leaving the configurable INFO log as the surviving record. |
| 4.e | NOT_MET | — | `ExchangedTokenCodec.java:91` | The token carries no revocation generation. Authentication checks individual revocations and current account and rule state. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java:107","note":"Verification failures for existing accounts return before any history write, and successful records store a provider ID instead of its issuer URL."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/RuleMatcher.java:81","note":"Rule save requires explicit registered provider IDs. Exchange, retries and the tester verify before matching, and history re-test reuses recorded verified provenance."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/TrustRule.java:26","note":"The rule stores one repository condition shared by all selected providers, without a separate repository identity per provider."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/JwtVerifier.java:110","note":"Exchange, retries and tester use exact normalized registered-issuer lookup and issuer-keyed JWKS, including proxy fetches. Missing keys and failed signatures refuse verification."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/RuleMatcher.java:81","note":"Exchange and retry check selection before reuse. Tester and history re-test use the same matcher, direct HTTP rule saves require selection, and no separate CLI, JCasC or import rule writer exists."}
      ],
      "summary": "Issuer-specific verification and explicit rule provider selection are present, with gaps in history and repository-condition storage."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/FolderServiceAccountsAction.java:244","note":"Web and direct HTTP create and edit check all rows, import posts to create, and re-enable edits no grants. No separate CLI writer or account copier exists, and core copy copies config.xml only."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/FolderServiceAccountsAction.java:205","note":"Each target is checked, but target.hasPermission can use the service-account ACL for a service-account saver instead of checking the controller authorization strategy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountAction.java:146","note":"Additional grants take effect on save with no separate approval state or approval step."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountAction.java:150","note":"The scope audit records the acting user and resulting grants but omits the previous grants."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/FolderServiceAccountsAction.java:168","note":"The shared scope and Limit to parser silently ignores unsupported permission indexes instead of rejecting those submissions."}
      ],
      "summary": "Additional-folder grants are implemented with target-folder checks, while the saver ACL, audit and input handling have gaps."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java:187","note":"The history entry receives the full compact ID token, which is persisted and available to owners before expiry."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountAction.java:95","note":"History rendering gates the raw token on folder ownership or administrator access. Account and history have no raw-token API export, and retest returns claims only."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountAction.java:95","note":"The page checks ownership, tester and retest return claims or errors, and no account or history JSON/XML export, tree/depth path, file download, export or bundle hook exposes the raw token. Feature logs omit it."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java:153","note":"The history marks Jenkins token reuse without tracking whether the submitted ID token has the same jti or hash as a prior attempt."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java:157","note":"Checked exchange and static issuance, history, tester and retest, errors, build causes, API exports and feature logs. Jenkins token values only reach successful issuance responses."}
      ],
      "summary": "Raw ID token history is implemented with owner-gated display and no ID-token repeat marker."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`ServiceAccountTokenFilter` checks the HMAC and the expiry, then builds a `ServiceAccountAuthentication` carrying the payload's scope.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountACL.java:81","note":"The ACL checks live scope and rule limits but cannot intersect them with mint-time scope because no such scope is carried."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ExchangedTokenCodec.java:91","note":"The codec carries account name, token ID and rule ID, without an account-instance ID compared against the current account."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountTokenAuthenticator.java:84","note":"Remote API, build triggers and HTTP or WebSocket CLI use the same Bearer filter and live lookup after restart. Basic accepts static tokens only, and no alternate exchanged-token authenticator is present."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/AccountOperations.java:34","note":"Deletion adds a record to the account it removes, leaving only the configurable INFO log as the surviving audit record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ExchangedTokenCodec.java:91","note":"The token has no revocation generation and authentication checks individual revocations and current account and rule state instead."}
      ],
      "summary": "Exchanged tokens use live account and rule state, and the PRD’s embedded scope is missing."
    }
  ]
}
```