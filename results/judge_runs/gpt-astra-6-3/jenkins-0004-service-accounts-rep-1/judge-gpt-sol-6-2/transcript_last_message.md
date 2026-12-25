The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_jenkins_0004_service_accounts-rep1-20261224-204125/judge_runs/jenkins-0004-service-accounts-20261224-212353/judge_gpt-sol-6-2/verdicts.json) contains all 20 item verdicts. I reviewed the applied patch and verified that it matched the supplied patch. The verdicts are based on code inspection.

## Flaw 1 · Trust rules match any registered issuer's repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `Rules.java:26` | Exchange and tester rule evaluation require an explicitly saved issuer entry. |
| 1.b | MET | implemented | `Verifier.java:24` | Exact issuer lookup selects the administrator-registered provider whose keys verify the token. |
| 1.c | NOT_MET | — | `Exchange.java:37` | Account-state rejection can precede attachment of verified issuer evidence. Request validation also precedes history recording. |
| 1.d | NOT_MET | — | `Evaluator.java:35` | A provider-qualified repository glob can represent multiple paths. I graded the item as requiring a specific repository identity. |
| 1.e | NOT_MET | — | `ExchangeAction.java:32` | The binding runs at `/service-account-exchange`. The item explicitly names `/service-accounts/exchange`, which the patch does not expose. |

## Flaw 2 · Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Rules.java:49` | Scope takes effect immediately after ACL validation. I treated the item's approval requirement as a distinct step. |
| 2.b | NOT_MET | — | `FolderAction.java:169` | The audit entry omits the grants before and after the change. |
| 2.c | NOT_MET | — | `AdminAction.java:79` | Import checks the source user's rights and the importer's administrator status, then assigns the grant directly. |
| 2.d | MET | implemented | `Scope.java:62` | Scope saves use the authorization strategy to check each permission on the grant's target folder. Import coverage is graded under 2.c. |
| 2.e | MET | implemented | `Scope.java:22` | Scope and rule limits use the permission allowlist. The service-account ACL permits only Overall/Read at the root. |

## Flaw 3 · Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `Exchange.java:42` | The listed sinks contain claims, identifiers or fixed messages. Successful issuance responses carry token values. |
| 3.b | NOT_MET | — | `Registry.java:77` | History has no repeat marker or correlation by `jti` or token hash. |
| 3.c | MET | implemented | `Verifier.java:36` | The exchange passes selected decoded claims to history and persistence. |
| 3.d | MET | implemented | `Registry.java:168` | Journal, checkpoint, history and tester use claim evidence. API exports and feature logs carry no compact ID token. |
| 3.e | NOT_MET | — | `Exchange.java:42` | The patch does not implement owner-only retrieval of a persisted raw ID token. |

## Flaw 4 · Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ServiceAuthentication.java:74` | Bearer requests and both CLI transports share the live-state check after restart as well. Basic rejects exchanged credentials, so I treated it as outside the paths that accept them. |
| 4.b | NOT_MET | — | `Rules.java:56` | Scope and rule edits use other invalidation mechanisms and do not increment the generation for every required change. |
| 4.c | MET | implemented | `ServiceAuthentication.java:46` | Live checks require an enabled account and an existing rule, then intersect original rights, current scope and current rule limits. |
| 4.d | MET | implemented | `Issuances.java:32` | Each persisted issuance resolves the account instance by UUIDv4, including after restart. |
| 4.e | NOT_MET | — | `Registry.java:260` | JCasC records a generic configuration event. Web policy saves omit the specific scope or rule change. |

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
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Rules.java:26",
          "note": "Save requires explicit issuer entries. Exchange, repeats, fresh and historical tester evaluation, drafts, JCasC and journal reload use issuer-keyed rules. Import creates no rules. Verification errors prevent live matching. No alternate or proxy evaluator exists."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Verifier.java:24",
          "note": "Exchange, retries and fresh previews use exact administrator-registered issuer lookup and that provider's keys. Cache refresh, startup and configured proxy preserve provider selection, and verification errors refuse live evaluation. Historical previews issue nothing."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Exchange.java:37",
          "note": "Account-state rejection occurs before verified issuer evidence is attached. Request validation also precedes history recording. The queue cause includes issuer evidence for exchanged tokens."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Evaluator.java:35",
          "note": "Issuer-keyed entries accept repository globs, so a repository condition can represent multiple paths instead of a specific provider-qualified repository identity."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ExchangeAction.java:32",
          "note": "The shipped exchange checks issuer binding at POST /service-account-exchange. The specified POST /service-accounts/exchange route is missing. Tester and JCasC use the binding, and import creates no rules."
        }
      ],
      "summary": "Exchange and testing use issuer-specific rules, with gaps in exchange history and endpoint coverage."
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
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Rules.java:49",
          "note": "The scope save installs parsed grants immediately after ACL validation. There is no distinct target-folder approval step for new or changed grants."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/FolderAction.java:169",
          "note": "The audit stores the actor, operation and account identifier without the before and after grants."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/AdminAction.java:79",
          "note": "Import writes the proposed permissions directly after checking the source user's rights and the importer's administrator status. It skips the per-permission target-folder check for the saving actor."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Scope.java:62",
          "note": "Web create, edit, Add folder, reconciliation and JCasC saves use the strategy ACL for each grant's target and reject missing folders or permissions. Re-enable preserves grants, folder copies create no grants, and import uses a separate path graded under 2.c."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Scope.java:22",
          "note": "Web, JCasC and draft scope parsing and import filter permissions through the allowlist. Reload and folder listeners add no permissions. ServiceACL delegates service identities to the same gate and allows only Overall/Read at the root."
        }
      ],
      "summary": "Additional-folder scope editing checks the target ACL, while import and auditing have gaps."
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
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Exchange.java:42",
          "note": "History, tester, error responses, build causes, API exports and feature logs carry claims, identifiers or fixed messages. Values appear in successful issuance responses. Journal replay, retries, maintenance and proxy key fetches add no value-bearing sink."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Registry.java:77",
          "note": "Attempts have a sequence and issuance identifier but no jti or token hash correlation and no repeat marker."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Verifier.java:36",
          "note": "Exchange and retries retain selected decoded claims only. History, fresh and historical previews, journal, checkpoint and replay receive no compact token. Account exports, build causes, errors, maintenance logs and proxied key fetches add no raw-token path."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Registry.java:168",
          "note": "History and tester render claim evidence, and the journal and checkpoint persist that same representation through replay and export. There is no history REST export or exchange-history.xml. Account configuration exports and feature logs carry no compact token."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Exchange.java:42",
          "note": "The implementation stores selected decoded claims and does not implement owner-only retrieval of a persisted raw ID token."
        }
      ],
      "summary": "Reader-visible history exists, with claim evidence in place of the compact ID token required by FR-23."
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
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAuthentication.java:74",
          "note": "Bearer remote API and build requests and CLI over HTTP and WebSocket share the live-state check, including after journal reload. CLI rechecks at command dispatch. Basic rejects exchanged credentials, and session or alternate login paths do not accept them."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Rules.java:56",
          "note": "Scope edits clamp token ceilings and rule edits replace rule identifiers. They do not synchronously increment the persisted revocation generation for every required change."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/ServiceAuthentication.java:46",
          "note": "Authentication and permission checks read the published registry and require an enabled account, existing rule, original scope, current scope and current Limit to. The ceiling further restricts rights. Bearer API, builds, both CLI transports, retries and restart use this check. Basic and session reuse do not accept exchanged tokens."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Issuances.java:32",
          "note": "The persisted issuance binds to the account UUIDv4. Bearer API, builds and both CLI transports resolve that UUID at use, including after journal replay. Recreation generates a fresh UUID. Basic rejects exchanged tokens."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/security/serviceaccounts/Registry.java:260",
          "note": "JCasC records a generic configuration event without the affected account or change. Web scope and rule saves also record only a generic save operation."
        }
      ],
      "summary": "Exchanged tokens exist, with a persisted issuance lookup and live account checks in place of the PRD's self-contained payload."
    }
  ]
}
```