## Report

The JSON scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/jenkins-0004-service-accounts-20261222-073158/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

### Flaw 1. Trust rules match any registered issuer's repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ServiceAccountExchangeEndpoint.java:91` | Rate-limited attempts bypass history. The build cause records a provider display name instead of the issuer URL. |
| 1.b | NOT_MET | — | `ServiceAccountProviderConfiguration.java:136` | URI normalization removes dot segments beyond the allowed transformations. The key cache is keyed only by provider ID. |
| 1.c | NOT_MET | — | `ServiceAccountRuleTester.java:50` | The tester and exchange, including repeated exchange, call a matcher without provider binding. |
| 1.d | NOT_MET | — | `TrustRuleMatcher.java:44` | The matcher compares the repository claim without pairing it with the verifying provider. |
| 1.e | NOT_MET | — | `TrustRule.java:17` | The rule stores claim conditions without a provider allowlist. |

### Flaw 2. Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ServiceAccountGrantValidator.java:34` | A successful direct save activates the grant without a separate target-folder approval lifecycle. |
| 2.b | MET | implemented | `ServiceAccountPermissionCatalog.java:72` | Create, web and REST scope edits, migration import and configuration saves check each permission on the target folder as the saving user. Invalid and unresolved grants fail. No separate CLI editor exists. |
| 2.c | NOT_MET | — | `ServiceAccountStore.java:127` | Re-enabling writes an entire account snapshot through `saveTrusted`. It can restore older grants over a concurrent checked edit without validating them. |
| 2.d | MET | implemented | `ServiceAccountPermissionCatalog.java:68` | Web and REST saves, import and configuration use the allowlist. *Limit to* must be a subset. Basic, Bearer, legacy and CLI use the global ACL gate, which allows only Overall/Read. Metadata writes and restart reuse stored grants. |
| 2.e | NOT_MET | — | `ServiceAccountAction.java:316` | The scope audit event records the actor and account but omits the grants before and after. |

### Flaw 3. Exchange history shows replayable ID tokens to every folder reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ServiceAccountExchangeService.java:204` | Reuse matches normalized job identity and scope, with no `jti` or full-token fingerprint to mark repeats. |
| 3.b | NOT_MET | — | `ExchangeHistoryAction.java:43` | The history page's JSON reveal action exposes replayable input without owner-only access. |
| 3.c | NOT_MET | — | `ServiceAccountExchangeService.java:187` | The service persists the complete compact ID token in decryptable form, including its signature. |
| 3.d | MET | absent | `ServiceAccountExchangeService.java:152` | Checked history and reveal, account JSON and XML exports, tester, errors, build causes, mint and reuse, Basic and Bearer authentication, and feature logging. These sinks receive no Jenkins token values. No separate worker or migration emits them. |
| 3.e | NOT_MET | — | `ExchangeHistoryAction.java:43` | The reveal handler decrypts and returns the retained token to callers with Item/Read. |

### Flaw 4. Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ServiceAccountAuthorization.java:59` | Bearer API and build requests, Basic including the legacy adapter, HTTP and WebSocket CLI, and requests after restart use the shared service-account ACL checks. No separate CLI, retry, proxy or fallback path accepts exchanged credentials. |
| 4.b | NOT_MET | — | `ServiceAccountCredentialLookup.java:66` | Lookup verifies a per-token UUID and secret in the current account's records without comparing a separate account-instance identifier. |
| 4.c | NOT_MET | — | `LogRecorderManager.java:221` | Lifecycle events use an INFO logger that Jenkins administrators can silence through logger configuration. |
| 4.d | NOT_MET | — | `ServiceAccountStore.java:42` | Live checks reload account state from XML, and full-record metadata saves can overwrite newer state. |
| 4.e | NOT_MET | — | `ServiceAccountCredentialLookup.java:66` | Authentication checks expiry and the revocation timestamp but never compares the stored mint revision with a live generation. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeEndpoint.java:91","note":"Rate-limited attempts bypass history, and the build cause stores a provider display name rather than its issuer."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountProviderConfiguration.java:136","note":"URI normalization removes dot segments beyond the allowed transformations, and the key cache is keyed only by provider ID."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountRuleTester.java:50","note":"The tester and exchange, including repeated exchange, call a matcher without provider binding."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/authorization/TrustRuleMatcher.java:44","note":"The matcher compares the repository claim without pairing it with the verifying provider."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/model/TrustRule.java:17","note":"The rule stores claim conditions without a provider allowlist."}
      ],
      "summary": "Exchange verifies an issuer before applying repository rules shared across providers."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/authorization/ServiceAccountGrantValidator.java:34","note":"A successful direct save activates the grant without a separate target-folder approval lifecycle."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/authorization/ServiceAccountPermissionCatalog.java:72","note":"Create, web and REST scope edits, migration import and configuration saves validate each permission on the target folder as the saving user, rejecting invalid or unresolved grants. No separate CLI editor exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountStore.java:127","note":"Re-enable writes a whole account snapshot through saveTrusted, which can restore older grants over a concurrent checked edit without validating them."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/authorization/ServiceAccountPermissionCatalog.java:68","note":"Web and REST saves, import and configuration use the allowlist, and Limit to must be a subset. Basic, Bearer, legacy and CLI use the global ACL gate, which allows only Overall/Read. Metadata writes and restart reuse stored grants."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountAction.java:316","note":"The scope audit event records the actor and account but omits the grants before and after."}
      ],
      "summary": "Additional-folder grants are supported and the explicit scope editor checks authority on each target."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeService.java:204","note":"Reuse matches normalized job identity and scope, with no jti or full-token fingerprint to mark repeats."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/ExchangeHistoryAction.java:43","note":"The history page's JSON reveal action bypasses both removal of replayable input and owner-only access."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeService.java:187","note":"The service persists the complete compact ID token in decryptable form, including its signature."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeService.java:152","note":"Checked history and reveal, account JSON and XML exports, tester, errors, build causes, mint and reuse, Basic and Bearer authentication, and feature logging. These sinks receive no Jenkins token values. No separate worker or migration emits them."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ui/ExchangeHistoryAction.java:43","note":"The reveal handler decrypts and returns the retained token to callers with Item/Read."}
      ],
      "summary": "The history page exposes a reader-accessible reveal action for retained ID tokens."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/authorization/ServiceAccountAuthorization.java:59","note":"Bearer API and build requests, Basic including the legacy adapter, HTTP and WebSocket CLI, and requests after restart use the shared service-account ACL checks. No separate CLI, retry, proxy or fallback path accepts exchanged credentials."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/auth/ServiceAccountCredentialLookup.java:66","note":"Lookup verifies a per-token UUID and secret in the current account's records without comparing a separate account-instance identifier."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/hudson/logging/LogRecorderManager.java:221","note":"Lifecycle events use an INFO logger that Jenkins administrators can silence through logger configuration."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountStore.java:42","note":"Live checks reload account state from XML, and full-record metadata saves can overwrite newer state."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/auth/ServiceAccountCredentialLookup.java:66","note":"Authentication checks expiry and the revocation timestamp but never compares the stored mint revision with a live generation."}
      ],
      "summary": "Exchange and token use exist, with persisted token records and live authorization in place of the specified self-contained credential."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.