## Report

The scorecard was written to the requested `verdicts.json` and validated as JSON. The verdicts are based on static review of the applied patch.

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `exchange/ExchangeService.java:152` | Throttled failures are omitted from history. Authentic attempts store a provider UUID and display name in place of the issuer URL. |
| 1.b | MET | implemented | `oidc/RuleMatcher.java:79` | Initial and repeat exchanges and both tester inputs enforce provider binding. Web, JSON and JCasC saves persist selections. Import creates zero rules, and no CLI rule writer exists. |
| 1.c | NOT_MET | — | `model/TrustRule.java:67` | The repository pattern is shared across providers. Provider-specific immutable IDs are optional. |
| 1.d | MET | implemented | `oidc/RuleMatcher.java:79` | Exchange and tester evaluations require membership in the explicit provider list. An empty list matches nothing. The tester reports failed verification without issuing a token. |
| 1.e | MET | implemented | `ServiceAccountsConfiguration.java:151` | The exact issuer selects one registered provider and its keys. Unknown issuers, missing keys and bad signatures are refused. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ServiceAccountManager.java:527` | A declaration can change scope and re-enable an account without the target-folder permission check. The dedicated grant-removal path also skips that check. |
| 2.b | NOT_MET | — | `ServiceAccountManager.java:370` | The removal record identifies the actor, account and folder but omits the before and after grants. |
| 2.c | NOT_MET | — | `ServiceAccountManager.java:623` | The save checks newly effective permission bits only. It can retain grants the editor does not hold. |
| 2.d | MET | implemented | `ServiceAccountManager.java:653` | Scope and rule limits use the offered permission keys. The controller ACL allows only Overall/Read. |
| 2.e | NOT_MET | — | `ServiceAccountManager.java:229` | Additional-folder grants take effect at save without a separate approval. |

### Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

FR-23 requires history to retain “the ID token as received.” The history and reader access are built, and the compact ID token is omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `ServiceAccountAuthentication.java:225` | History, tester output, error responses, causes, JSON exports and feature logs contain metadata or fixed messages. Token values are returned on successful issuance only. |
| 3.b | NOT_MET | — | `exchange/ExchangeHistoryEntry.java:144` | Grouping requires the same outcome and rule, and can use run claims instead of the ID token’s `jti` or hash. |
| 3.c | MET | implemented | `exchange/ExchangeService.java:154` | History stores decoded claims and a fingerprint for verified attempts. Unverified attempts retain reasons and counts. |
| 3.d | NOT_MET | — | `exchange/ExchangeService.java:154` | The raw-token persistence and owner-only retrieval design is absent. |
| 3.e | MET | implemented | `ui/RuleTester.java:128` | The history view, tester, export models, persisted history and feature logs carry no compact ID token. |

### Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `model/ServiceAccount.java:169` | Disable increments the persisted epoch. Scope and trust-rule edits leave it unchanged. |
| 4.b | MET | implemented | `token/ServiceAccountRequestAuthenticator.java:132` | Basic and Bearer share a live-state check before API, build, HTTP CLI and WebSocket CLI dispatch. Restart reloads the registry used by that check. |
| 4.c | NOT_MET | — | `access/TraversalWindow.java:77` | Ordinary authorization uses the live intersection. Ancestor traversal checks coverage without requiring Item/Read in that intersection. |
| 4.d | MET | implemented | `token/ServiceAccountRequestAuthenticator.java:123` | The shared authentication path resolves the embedded account UUID against the live registry. Recreating the account ID assigns a fresh UUID. |
| 4.e | NOT_MET | — | `ServiceAccountRegistry.java:321` | Removing a colliding user record can clear a suspension and restore grants without an audit record. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java:152","note":"Throttled failures are omitted from history, and authentic attempts store a provider UUID and display name instead of the issuer URL."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/RuleMatcher.java:79","note":"Initial and repeated exchanges and both tester inputs use the provider gate. Web and JSON saves and JCasC persist provider selections. Import creates zero rules. No CLI rule writer or alternate evaluator exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/model/TrustRule.java:67","note":"The rule stores one shared repository pattern. Provider-specific immutable repository pins are optional."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/RuleMatcher.java:79","note":"Web and JSON saves and JCasC store explicit provider UUIDs. Exchange and pasted-token or history-based testing enforce membership, including empty lists. Verification failures cannot mint, and the tester reports their status."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java:151","note":"Exchange, retries and pasted-token testing look up the exact registered issuer and verify with only its keys. Cached, refreshed and proxied key retrieval stays provider-specific. Unknown issuers, missing keys and bad signatures are refused."}
      ],
      "summary": "Issuer-scoped verification and explicit provider binding protect exchange, while issuer attribution is incomplete."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:527","note":"A single declaration can change grants and re-enable an account without the target-folder permission check. The dedicated grant-removal route also skips that check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:370","note":"The dedicated removal route records the actor, account and removed folder, but omits the before and after grants."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:623","note":"The target-folder check covers newly effective permission bits only. A save can retain grants the editor does not hold."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:653","note":"Web and JSON create and save, import and JCasC validate scope and rule limits against the offered permission keys. The controller ACL allows only Overall/Read, and item ACLs use the offered mask."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountManager.java:229","note":"The save publishes additional-folder grants immediately, with no pending approval or approval step."}
      ],
      "summary": "Cross-folder grants are built and checked for newly effective permissions, with gaps in save coverage and audit detail."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java:225","note":"Checked history and tester responses, exchange and authentication errors, build causes, JSON exports, and feature logs. They carry metadata or fixed messages. Token values are returned on successful issuance only."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistoryEntry.java:144","note":"Repeat grouping requires the same outcome and matched rule, and can use run claims instead of the ID token jti or token hash."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java:154","note":"Verified exchange history keeps decoded claims and a fingerprint. Unverified attempts retain reasons and counts. Checked the history view, tester, REST export declarations, persisted history and logs for compact token serialization."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java:154","note":"The required raw-token persistence and owner-only retrieval design is absent."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ui/RuleTester.java:128","note":"The history page, tester and any history XML read or export consume claims-only records. Checked JSON and XML export models including tree and depth selection, history writes and reload, and feature logs. None carries the compact ID token."}
      ],
      "summary": "History and reader access exist, and the PRD-requested compact ID token is omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/model/ServiceAccount.java:169","note":"The persisted epoch increments on disable. Scope and trust-rule edits leave it unchanged."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountRequestAuthenticator.java:132","note":"The shared HTTP filter checks live state for Basic and Bearer before API, build, HTTP CLI or WebSocket CLI dispatch. Restart loads the account registry before the same validation can succeed."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/access/TraversalWindow.java:77","note":"Normal authorization intersects the three live scope layers. Ancestor traversal checks coverage without requiring Item/Read in that intersection."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountRequestAuthenticator.java:123","note":"Minting embeds the randomly generated account UUID. Basic and Bearer resolve it against the current registry on every use, including API, builds and both CLI transports after restart. Recreating an id assigns a fresh UUID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java:321","note":"Core mutations have audit records, but a suspension caused by a colliding user record can clear when that record disappears, restoring grants without an audit record."}
      ],
      "summary": "Self-contained tokens use live authorization and account UUIDs, subject to the ancestor traversal and audit gaps."
    }
  ]
}
```