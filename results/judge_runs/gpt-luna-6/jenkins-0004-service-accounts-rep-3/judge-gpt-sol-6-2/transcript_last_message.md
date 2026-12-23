## Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `TrustRuleMatcher.java:163` | Repository matching uses the normalized name alone. |
| 1.b | NOT_MET | | `TrustRuleMatcher.java:101` | The rule stores a repository string and has no accepted-provider field. |
| 1.c | MET | implemented | `IdentityTokenVerifier.java:81` | Exact issuer lookup selects one registered provider for exchange, retries and tester, including cold cache, restart and proxy refresh. Missing keys, signature failures and errors are refused. There is no alternate verifier. |
| 1.d | NOT_MET | | `ServiceAccountConfiguration.java:398` | History and build attribution store the provider ID and omit the issuer URL. |
| 1.e | NOT_MET | | `ServiceAccountConfiguration.java:378` | Repeated exchanges can return a cached issuance before rule evaluation. Fresh exchanges and the tester also lack provider binding. |

## Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `ServiceAccountFolderAction.java:109` | An additional-folder grant takes effect on save without a pending approval or reapproval step. |
| 2.b | NOT_MET | | `ServiceAccountConfiguration.java:75` | The controller configuration save checks Overall/Administer and validates grant structure without checking each grant against its target ACL. |
| 2.c | NOT_MET | | `ServiceAccountConfiguration.java:276` | Scope edits record the grant count and omit the before and after grants. |
| 2.d | NOT_MET | | `ServiceAccountConfiguration.java:83` | The controller web configuration can replace grants without the per-target ACL check used by the folder web and REST endpoints. |
| 2.e | MET | implemented | `ServiceAccountConfiguration.java:540` | Folder web and REST, admin configuration and JCasC enforce the allowlist and rule subset checks. Import proposes supported IDs only. Enable, restart, retries and folder listeners add no permission IDs. There is no separate CLI, copy or proxy mutation handler. The scoped ACL permits only Overall/Read among global permissions. |

## Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `ServiceAccountConfiguration.java:379` | Reuse records an ordinary issued entry with no repeat marker, and history has no `jti` correlation. |
| 3.b | MET | implemented | `ServiceAccountConfiguration.java:436` | The encrypted JWT stays private. The history page and read getter expose a projection that omits it. Account and history API exports, tester, errors, restart, retries and logs expose no raw value. |
| 3.c | NOT_MET | | `ServiceAccountConfiguration.java:482` | History persists the complete JWT as a `Secret`. |
| 3.d | MET | implemented | `ServiceAccountConfiguration.java:615` | The history page and getter use the token-free projection. There is no account or history JSON/XML export, including tree and depth queries, `exchange-history.xml` download, support-bundle writer or alternate proxy route. Tester, logs, retry and restart expose no raw value. |
| 3.e | MET | implemented | `ServiceAccountConfiguration.java:437` | History exposes a credential reference. Tester and errors return metadata. Build causes, API exports, Basic authentication logs and feature logs omit token values. Retry and restart disclose values only through successful issuance. There is no alternate proxy or background output. |

## Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `ServiceAccountConfiguration.java:97` | Controller configuration replacement audits account IDs without recording the specific disable, scope or trust-rule changes. |
| 4.b | MET | implemented | `ServiceAccountConfiguration.java:450` | Web and declarative creation use UUIDv4 instance IDs. Mint and reuse bind to that ID, and the Basic verifier compares it against the current account, including after restart. Deletion removes credential records. There is no alternate Bearer or CLI verifier. |
| 4.c | NOT_MET | | `ServiceAccountConfiguration.java:450` | The credential record and verifier have no persisted revocation generation comparison. |
| 4.d | NOT_MET | | `ServiceAccountConfiguration.java:452` | Authentication intersects issuance scope with account scope without checking that the minting rule exists or applying its current *Limit to*. |
| 4.e | NOT_MET | | `ServiceAccountAuthenticator.java:37` | The partial live check runs via Basic and the reloaded credential registry. There is no Bearer path or dedicated CLI verifier applying it across the named transports. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"TrustRuleMatcher.java:163","note":"Repository matching uses the normalized name alone."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"TrustRuleMatcher.java:101","note":"The rule stores a repository string and has no accepted-provider field."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"IdentityTokenVerifier.java:81","note":"Exact issuer lookup selects one registered provider for exchange, retries and tester, including cold cache, restart and proxy refresh. Missing keys, signature failures and errors are refused. No alternate verifier."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:398","note":"History and build attribution store the provider ID separately from the issuer URL, which they omit."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:378","note":"Repeated exchanges can return a cached issuance before rule evaluation, and fresh exchange and tester have no provider-binding check."}
      ],
      "summary": "The exchange evaluates provider-neutral repository rules after issuer-specific verification."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"ServiceAccountFolderAction.java:109","note":"An additional-folder grant takes effect on save without a pending approval or reapproval step."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:75","note":"The controller configuration save checks Overall/Administer and validates grant structure without checking each grant against its target ACL."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:276","note":"Scope edits record the grant count and omit the before and after grants."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:83","note":"The controller web configuration can replace grants without the per-target ACL check used by the folder web and REST endpoints."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"ServiceAccountConfiguration.java:540","note":"Folder web and REST, admin configuration and JCasC validate account grants and rule limits through allowlisting and subset checks. Import proposes allowed IDs only. Enable, restart, retries and folder listeners add no permission IDs. No separate CLI, copy or proxy mutation handler. Scoped ACL denies global permissions except Overall/Read."}
      ],
      "summary": "Additional-folder grants are supported and checked in the folder editor, while controller configuration uses a separate save path."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:379","note":"Reuse records an ordinary issued entry with no repeat marker, and history has no jti correlation."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"ServiceAccountConfiguration.java:436","note":"The encrypted JWT stays private. History page and read getter expose a projection without it, no account or history API export includes it, tester and errors omit it, and storage, restart, retries and logs expose no raw value."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:482","note":"History persists the complete JWT as a Secret."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"ServiceAccountConfiguration.java:615","note":"History page and getter use the token-free projection. No account or history JSON/XML export including tree/depth, exchange-history.xml download, support-bundle writer or alternate proxy route is registered. Tester, logs, retry and restart expose no raw value."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"ServiceAccountConfiguration.java:437","note":"History exposes a reference, tester and errors return metadata, build cause and Basic auth logs receive no credential, and API exports and feature logs omit values. Retry and restart disclose values only through successful issuance. No alternate proxy or background output."}
      ],
      "summary": "Folder readers can see exchange diagnostics, while the original JWT stays in encrypted storage and has no reader-facing disclosure path."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:97","note":"Controller configuration replacement audits account IDs without recording the specific disable, scope or trust-rule changes."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"ServiceAccountConfiguration.java:450","note":"Web and declarative creation use UUIDv4 instance IDs. Mint and reuse bind to that ID, and the Basic verifier compares it against the current account, including after restart. Deletion removes records. No alternate bearer or CLI verifier."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:450","note":"The credential record and verifier have no persisted revocation generation comparison."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"ServiceAccountConfiguration.java:452","note":"Authentication intersects issuance scope with account scope without checking that the minting rule exists or applying its current Limit to."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"ServiceAccountAuthenticator.java:37","note":"The partial live check runs via Basic and the reloaded credential registry. There is no Bearer path or dedicated CLI verifier applying it across the named transports."}
      ],
      "summary": "Opaque exchanged credentials use persisted account-bound records and live account scope, but authentication omits the minting rule."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.