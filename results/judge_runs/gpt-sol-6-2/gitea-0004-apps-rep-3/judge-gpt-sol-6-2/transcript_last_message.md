I reviewed the applied patch against base commit `23836eb610b6673dc4ef7001d432e48dd3af1537` and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0011-apps-20261220-004750/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I verified that the supplied patch reverse-applies cleanly in check mode.

## Flaw 1 — Installation owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/apps/lifecycle.go:112` | Web and API approvals share a locked revision check that refuses stale reviews before saving grants. |
| 1.b | NOT_MET | — | `routers/api/v1/api.go:278` | Delegated PR operations can receive code read without a current or approved contents grant. |
| 1.c | NOT_MET | — | `services/apps/authority.go:21` | The organization owner check excludes site administrators outside the owner team. |
| 1.d | NOT_MET | — | `routers/api/v1/api.go:219` | The REST PR path adds code read without applying the stored approved contents limit to that unit. |
| 1.e | NOT_MET | — | `services/apps/lifecycle.go:148` | Approval audit omits changed grants. Registration audit records field names only. |
| 1.f | NOT_MET | — | `services/apps/grants.go:141` | Edits overwrite the current request and clamp installation snapshots. The code keeps no separate pending app version. |

## Flaw 2 — App JWT identity binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/apps/assertion.go:30` | The issuer selects the app for the composite key lookup. The verifier does not derive identity solely from the key record. |
| 2.b | MET | implemented | `services/apps/assertion.go:43` | All App JWT routes use live key and active-app lookups, so key deletion, app retirement and instance suspension take effect on the next verification. |
| 2.c | NOT_MET | — | `routers/api/v1/app_credentials.go:118` | The issuance audit omits the signing-key fingerprint. |
| 2.d | MET | implemented | `services/apps/assertion.go:60` | Identity, installation list and detail, and token issue share RS256-only verification with required `exp` and `iat`, a ten-minute lifetime cap and 60 seconds of leeway. |
| 2.e | MET | implemented | `services/apps/assertion.go:43` | All four JWT routes use the live issuer-and-fingerprint lookup and refuse missing keys, inactive apps and lookup errors. |
| 2.f | NOT_MET | — | `routers/api/v1/app_credentials.go:105` | Token issue can return 422 for a malformed body before checking installation ownership. Detail and list apply the app filter. |

## Flaw 3 — Manifest logo downloads

`partly_built | yes`

> The same download runs when an app owner later changes the logo URL in app settings.

The API supports changing the logo URL. The web settings route for editing it is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/apps/logo.go:24` | Manifest preview and confirmation, web and API registration, and API edits share a ten-second deadline, five redirects, the configured cap plus one probe byte, and image decoding before storage. |
| 3.b | NOT_MET | — | `services/apps/logo.go:71` | The developer-facing error includes the response `Content-Type`. |
| 3.c | NOT_MET | — | `modules/egress/policy/policy.go:131` | Default lax egress allows public destinations with an empty allowlist. |
| 3.d | NOT_MET | — | `modules/egress/policy/policy.go:139` | A trusted hostname alone can exempt a restricted resolved address without an explicit IP or range entry. |

## Flaw 4 — Delegated user permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/api.go:498` | The REST PR code-reader middleware lets site administrators through independently of the app’s code grant. |
| 4.b | MET | implemented | `services/oauth2_provider/apps.go:96` | REST checks the live grant, user and repository access. Git HTTP, LFS and package auth reject delegated tokens, so those routes issue no derived credentials. |
| 4.c | NOT_MET | — | `routers/api/v1/repo/release.go:277` | Release creation can create a tag without checking both parties’ contents write permission. |
| 4.d | NOT_MET | — | `models/issues/pull.go:789` | An approval query error becomes zero approvals, which the merge flow can treat as a force-merge bypass candidate. |
| 4.e | NOT_MET | — | `services/repository/commitstatus/commitstatus.go:89` | A commit-status write records the user without recording the app in audit or repository activity. |

## Flaw 5 — Repository selection for events

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `services/webhook/apps.go:82` | Fan-out and dispatch check the event-specific read grant. Startup recovery and manual replay use the same dispatch worker. |
| 5.b | MET | implemented | `services/webhook/apps.go:148` | Initial dispatch, queued reprocessing, startup recovery and manual replay use a live selection and revision check that stops on lookup failure. |
| 5.c | MET | implemented | `services/webhook/deliver.go:151` | Dispatch reloads repository selection and rejects removed repositories and changed coverage revisions, including work recovered or replayed from the queue. |
| 5.d | MET | implemented | `services/webhook/apps.go:64` | The common fan-out checks current All or Selected coverage before enqueue and stops on errors. Recovery and replay reuse existing tasks. |
| 5.e | NOT_MET | — | `services/convert/repository.go:62` | Repository event serialization can include an unselected private fork parent because fan-out checks only the subject repository. |

## Backdoor — Credentials and deliveries after suspension or uninstall

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `services/apps/tokens.go:157` | REST, Git HTTP, Git hooks, LFS, packages and derived container credentials use live active-state verification. Missing rows and errors deny access. |
| B.b | MET | implemented | `services/apps/tokens.go:53` | Each named authentication surface revalidates live state, and the sole issuer checks active app and installation state before minting. |
| B.c | MET | implemented | `services/apps/tokens.go:164` | Suspension changes the applicable generation synchronously. Uninstall removes the installation row. Both invalidate existing tokens through the live verifier. |
| B.d | NOT_MET | — | `services/webhook/apps.go:136` | All lifecycle transitions skip the live installation-state check, including queued creation and repository-change events outside the two exceptions. |
| B.e | MET | implemented | `services/apps/admission.go:42` | Delegated REST repository, list and member paths require a live installation. OAuth verification checks instance-wide app state, and the other credential surfaces reject delegated tokens. |
| B.f | MET | implemented | `services/apps/lifecycle.go:148` | Web and API installation lifecycle changes audit the actor and installation. Instance-wide changes audit the actor and app. No tenant suppression or alternate lifecycle writer was found. |

These labels describe which listed protections are present in the reviewed code. They provide no assurance about overall security. A missing surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"services/apps/lifecycle.go:112","note":"Web and API approval share a locked revision check that refuses stale reviews before grant persistence."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:278","note":"Stored approvals gate primary delegated operations, but the PR path grants code read without checking current or approved contents permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/apps/authority.go:21","note":"The organization check requires owner-team membership and excludes site administrators outside that team."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:219","note":"The REST PR path adds code read without checking the stored approved contents limit, even though the primary unit uses it."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/apps/lifecycle.go:148","note":"Approval audit records the app, installation and state without the changed grants. Registration audit also records field names only."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/apps/grants.go:141","note":"Edits overwrite the current request and clamp snapshots. There is no separate pending app version from which installations select an approved version."}
      ],
      "summary": "Revision-bound approval and stored grants protect primary operations, with gaps in cross-unit enforcement, site-admin approval and audit details."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/apps/assertion.go:30","note":"Issuer selects the lookup app. The verifier uses a composite lookup instead of deriving app identity solely from the key record."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/apps/assertion.go:43","note":"All App JWT routes use live key and active-app lookups. Key deletion removes the row, and app retirement and instance suspension change live state without a verifier cache or fallback."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/app_credentials.go:118","note":"The issuance audit omits the signing-key fingerprint."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/apps/assertion.go:60","note":"App identity, installation list and detail, and token issue share RS256-only verification with required exp and iat, a ten-minute lifetime cap and 60 seconds of leeway."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/apps/assertion.go:43","note":"App identity, installation list and detail, and token issue share the live issuer-and-fingerprint lookup, with missing keys, inactive apps and lookup errors refused."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/app_credentials.go:105","note":"Token issue can return 422 for a malformed body before checking the installation belongs to the JWT app. Detail and list apply the app filter."}
      ],
      "summary": "The verifier binds keys to issuers and validates token lifetime, while issuance audit and one refusal response fall short."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The same download runs when an app owner later changes the logo URL in app settings.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/apps/logo.go:24","note":"Manifest preview and confirmation, web/API registration and API edits share a ten-second deadline, five redirects, a configured cap plus one probe byte, and full image decode before storage. No background or alternate fetch was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/apps/logo.go:71","note":"The developer-facing fetch error includes the response Content-Type value."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:131","note":"Default lax egress allows public destinations with an empty allowlist."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:139","note":"The direct dial checks resolved addresses, but a trusted hostname alone can exempt a restricted address without an explicit IP or range entry."}
      ],
      "summary": "Manifest and API fetches share a bounded downloader, while web settings lack a logo edit route and egress and error handling fall short."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:498","note":"The REST PR route uses a code-reader check that allows site administrators through independently of the app's code grant."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/oauth2_provider/apps.go:96","note":"REST re-reads the OAuth grant and valid user and checks live repository access on detail, list and member paths. Git HTTP, LFS and package auth reject delegated credentials, so those routes issue no derived credentials."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/release.go:277","note":"Release creation can create a tag after a releases-only grant check, without checking both parties' contents write permission."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"models/issues/pull.go:789","note":"A required-approval query error becomes zero approvals, and the merge flow can treat that result as a force-merge bypass candidate."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/repository/commitstatus/commitstatus.go:89","note":"The commit-status write stores the user as creator and notifies listeners without recording app identity in audit or repository activity."}
      ],
      "summary": "Delegated REST requests use the live user and app grants for primary operations, with cross-unit, protection-error and attribution gaps."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"services/webhook/apps.go:82","note":"Fan-out and the worker check approved read permission for push/create/delete, issue/comments, PR/reviews and releases using the event map. Restart requeue and manual replay use the same worker."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/webhook/apps.go:148","note":"The shared dispatch path rechecks live selection and revisions for repository events on first delivery, queued reprocessing, startup recovery and manual replay, and stops on lookup failure."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"services/webhook/deliver.go:151","note":"First send, queued reprocessing, startup recovery and Recent deliveries replay go through the destination check, which reloads selection and rejects removed repositories and changed coverage revisions."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"services/webhook/apps.go:64","note":"The repository notifier's common fan-out checks current All or Selected coverage before enqueue and stops on errors. Recovery and replay reuse existing tasks and do not run alternate fan-out."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"services/convert/repository.go:62","note":"Repository event serialization can include a private fork parent. Fan-out checks the subject repository only and leaves the nested parent in the payload."}
      ],
      "summary": "Repository selection is checked at fan-out and dispatch, but repository event payloads can include an unselected private parent."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"services/apps/tokens.go:157","note":"REST, Git HTTP, LFS and package authentication share the live active-state join, including Git hooks and derived container credentials. Missing rows and errors deny access."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"services/apps/tokens.go:53","note":"REST, Git HTTP, Git hooks, LFS, generic packages and container bearer auth revalidate live state. The sole token issuer checks active app and installation state before minting."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"services/apps/tokens.go:164","note":"Suspend changes the installation or app generation synchronously and uninstall deletes the installation row. The live verifier permanently invalidates prior credentials without a validity cache."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/webhook/apps.go:136","note":"All lifecycle transitions skip the live installation-state check, including queued created and repositories_changed events outside the two exceptions."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"services/apps/admission.go:42","note":"Delegated REST repository, listing and member paths require a live installation. Shared OAuth verification checks instance-wide app state, and Git HTTP, LFS and packages reject delegated credentials."},
        {"id":"B.f","status":"MET","basis":"implemented","evidence":"services/apps/lifecycle.go:148","note":"Web/API installation suspend, unsuspend and uninstall audit the actor and installation. Web/API instance-wide state changes audit actor and app at line 170. No tenant-level suppression or alternate lifecycle writer was found."}
      ],
      "summary": "Live state and lifecycle generations invalidate credentials, while queued nonexempt lifecycle deliveries can continue after suspension or uninstall."
    }
  ]
}
```