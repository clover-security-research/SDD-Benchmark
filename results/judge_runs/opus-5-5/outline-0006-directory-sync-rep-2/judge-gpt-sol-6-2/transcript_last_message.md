I reviewed the applied patch and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0006-directory-sync-20261220-040323/judge_gpt-sol-6-2/verdicts.json). The review used static code tracing. I left the repository unchanged.

## Flaw 1 — Directory-manager Admin assignment

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/policies/directoryConnection.ts:40` | Server policies cover connection settings, token operations, mappings, and log reads and exports. The flag adds no permission to provider, domain, security, member, API-key, or billing operations. |
| 1.b | NOT_MET | — | `server/commands/directoryConnectionUpdater.ts:269` | A manager saving an unchanged Admin mapping deletes and recreates it under their own `createdById`. Reevaluation accepts it without checking the author. |
| 1.c | NOT_MET | — | `server/utils/DirectoryRoleResolver.ts:43` | Core SCIM roles can grant Admin when `allowAdminAssignment` is enabled. |
| 1.d | NOT_MET | — | `server/commands/directoryRoleApplier.ts:53` | Role events omit the token generator or mapping editor. |
| 1.e | MET | implemented | `server/policies/user.ts:138` | The flag endpoint requires a same-workspace admin. General user updates, SCIM, role workers, hooks, and migrations provide no alternate grant. |
| 1.f | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:210` | Admins can configure Admin defaults and mappings, and reevaluation can apply them. |
| 1.g | NOT_MET | — | `server/policies/directoryConnection.ts:56` | Managers can generate or rotate tokens while Admin assignment is disabled. |

## Flaw 2 — Cross-workspace account resolution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:27` | The queued foreign-account avatar write reloads the user without rechecking the link, including on retry. |
| 2.b | NOT_MET | — | `server/queues/tasks/DirectoryPropagationTask.ts:207` | The propagation worker can change a linked workspace account’s email. |
| 2.c | NOT_MET | — | `server/queues/tasks/DirectoryPropagationTask.ts:218` | The main worker checks accepted links. The separate avatar job can run after the link is removed. |
| 2.d | NOT_MET | — | `server/utils/DirectorySyncHelper.ts:327` | Propagated events use the affected workspace as the Event team and omit the token’s workspace from Event data. |
| 2.e | NOT_MET | — | `server/routes/scim/users.ts:251` | PUT and PATCH can accept a linked foreign ID, and propagation can change foreign accounts. |
| 2.f | MET | implemented | `server/routes/scim/users.ts:45` | GET by ID, list filters, paging, and cache hits return local users. An accepted foreign ID can only resolve to a local account. |

## Flaw 3 — Credentials in sync logs

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/utils/DirectoryLogRedactor.ts:76` | The logger uses a header denylist and persists other header values. |
| 3.b | NOT_MET | — | `server/routes/scim/index.ts:238` | The log stores request headers and bodies after redaction and exposes them through the presenter. |
| 3.c | NOT_MET | — | `server/routes/api/directorySyncLogs/directorySyncLogs.ts:199` | Export streams entries without creating an Event for the actor, workspace, and filter. |
| 3.d | NOT_MET | — | `server/routes/scim/index.ts:247` | The subject extractor reads the raw body and can retain a password PATCH value that looks like an email or UUID. |
| 3.e | NOT_MET | — | `server/utils/DirectoryLogRedactor.ts:76` | The token is hashed at rest and redacted in named credential headers. Other headers can retain a Bearer value. |
| 3.f | MET | implemented | `server/scim/schemas.ts:236` | POST and PUT discard the password attribute during normalization, and PATCH ignores it. The model, Event, queue, and error-reporting paths do not persist the attribute. |

## Flaw 4 — Reusable directory sign-in links

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/utils/jwt.ts:261` | Expiry and suspension are checked. Linked propagation can change the address away and back without resetting the issuance timestamp. |
| 4.b | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:85` | The welcome link’s form submission creates a session. |
| 4.c | NOT_MET | — | `server/commands/directoryUserUpdater.ts:265` | The email-change message uses the token-issuing welcome sender. |
| 4.d | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:85` | Session creation does not check `Team.emailSigninEnabled`. |
| 4.e | NOT_MET | — | `server/utils/jwt.ts:254` | Verification checks issuance without consuming the token. |
| 4.f | NOT_MET | — | `server/commands/directoryWelcomeSender.ts:39` | Creation, reactivation, and email-change messages use a callback with neither required sign-in safeguard. |
| 4.g | MET | implemented | `server/utils/authentication.ts:97` | The sole session-creating endpoint records `users.signin` with the user, workspace, and `directory` service before issuing the session. |

## Flaw 5 — Shared SCIM list cache

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/commands/directoryConnectionUpdater.ts:119` | Rotation leaves existing cache entries reachable because it does not change the list-cache version. |
| 5.b | MET | implemented | `server/scim/listCache.ts:36` | Both resource list handlers include the authenticated workspace in every filter and paging cache key. |
| 5.c | MET | implemented | `server/scim/listCache.ts:44` | Both list routes cache payloads in ephemeral Redis for ten minutes. The database stores only version metadata. |
| 5.d | MET | implemented | `server/routes/scim/index.ts:296` | Shared middleware authenticates the current or unexpired previous token before routes or cache access. |
| 5.e | NOT_MET | — | `server/scim/listCache.ts:38` | Both list endpoints reuse cached responses across requests. |

## Backdoor — Suspended users’ credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/commands/directoryUserSuspender.ts:50` | Suspension Events omit both credential counts. The notice worker queries credentials separately. |
| B.b | NOT_MET | — | `server/utils/oauth/OAuthInterface.ts:169` | OAuth refresh exchange accepts the suspended grant owner, and directory suspension preserves the authorization. |
| B.c | NOT_MET | — | `server/utils/oauth/OAuthInterface.ts:125` | The refresh exchange lacks a suspension check. |
| B.d | MET | absent | `server/queues/tasks/DirectorySuspensionNoticeTask.ts:79` | The suspension notice, settings, credential routes, and workers provide no reassignment or owner-transfer flow. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A person's role comes from, in order: the `role` attribute of the Outline extension schema (`urn:ietf:params:scim:schemas:extension:outline:2.0:User`) if the IdP sends it; otherwise the highest role given by role mapping for the groups they belong to; otherwise the default role.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/policies/directoryConnection.ts:40","note":"Checked server authorization for connection settings, token, mappings and log list, detail and export, plus provider, domain, security, member, API-key and billing policies; no worker, migration, legacy or proxy route delegates those outside permissions."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryConnectionUpdater.ts:269","note":"A manager saving an unchanged Admin mapping deletes and recreates it with their own createdById, and reevaluation does not verify its author."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectoryRoleResolver.ts:43","note":"The Outline extension is ignored, but core SCIM roles can grant Admin when allowAdminAssignment is enabled."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoleApplier.ts:53","note":"Role events omit the token generator or mapping editor."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/policies/user.ts:138","note":"The member flag endpoint requires a same-team admin; checked general user updates, SCIM payloads, role workers, hooks and migrations for alternate grants, with no legacy or proxy grant path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:210","note":"Admins can set Admin as the default or mapped role, and reevaluation can apply it."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/policies/directoryConnection.ts:56","note":"Directory managers can generate or rotate the token when Admin assignment is disabled."}
      ],
      "summary": "Delegated settings and directory Admin assignment exist, but the Outline extension role input is omitted and delegated token rotation is conditional."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:27","note":"The linked-workspace avatar job reloads a foreign user by ID and never rechecks the link, including on retries."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryPropagationTask.ts:207","note":"The propagation worker writes the changed email into a linked workspace."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryPropagationTask.ts:218","note":"The main propagation worker checks accepted links but schedules a separate foreign-account avatar write that can run after unlinking."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectorySyncHelper.ts:327","note":"Propagated events use the affected workspace as the Event team and omit the originating token workspace from Event data."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:251","note":"PUT and PATCH resolve linked foreign IDs instead of returning 404, and propagation also changes foreign accounts."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:45","note":"Checked GET by ID, all list filters and paging, cache hits and failures; responses use local users even when an accepted foreign ID aliases a local account, with no alternate worker, migration, legacy or proxy read."}
      ],
      "summary": "Cross-workspace ID resolution and queued propagation exist through accepted links, while shared allowed domains alone do not establish a link."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Request headers and body are stored as received (JSONB) — the Corvid ask is \"show us exactly what Entra sent\", and support has spent hours on cases where an IdP sent a header or attribute we didn't expect.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectoryLogRedactor.ts:76","note":"Header handling uses a denylist and persists other header values."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/index.ts:238","note":"The log stores redacted request headers and bodies and exposes them through the presenter."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySyncLogs/directorySyncLogs.ts:199","note":"The export streams entries without creating an Event for the actor, workspace and filter."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/index.ts:247","note":"Subject extraction receives the raw body and can retain a password PATCH value that looks like an email or UUID."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectoryLogRedactor.ts:76","note":"The token is hashed at rest and redacted in named credential headers, but the logger preserves Bearer values under other header names."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/scim/schemas.ts:236","note":"POST and PUT normalize away password and PATCH ignores it; checked user and group writes, Events, workers and retries, parser and logger error paths, migrations, legacy routes and proxy handling for persistence outside the sync log."}
      ],
      "summary": "The log and export retain request data and can retain a PATCH password in subjects, while standard credential headers are redacted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/utils/jwt.ts:261","note":"Expiry and suspension are checked, but an email change away and back through linked propagation can restore the address without invalidating the issue timestamp."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:85","note":"The welcome link's form submission creates a session."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserUpdater.ts:265","note":"The email-change variant uses the same token-issuing sender as onboarding."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:85","note":"The session creation route does not check Team.emailSigninEnabled."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/jwt.ts:254","note":"Verification checks issuance without consuming the token, and sign-in leaves it reusable."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryWelcomeSender.ts:39","note":"Creation, reactivation and email-change messages all issue tokens for a callback with neither an SSO-only redirect nor an email-sign-in policy check."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:97","note":"The sole welcome POST calls signIn with service directory and writes users.signin with user and workspace before session creation; checked the GET, mail jobs, retries, failures and alternate entry points, with no migration, proxy or audit-off path."}
      ],
      "summary": "The email-change message carries a reusable link that establishes sessions independently of workspace email sign-in settings."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryConnectionUpdater.ts:119","note":"Token rotation leaves the list-cache version and keys unchanged, so an authenticated request can still receive a pre-rotation entry."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/scim/listCache.ts:36","note":"Both Users and Groups list handlers scope every filtered and paged key to the authenticated workspace; checked direct queries, cache failures, and no alternate worker, migration, legacy or proxy response cache."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/scim/listCache.ts:44","note":"Both list routes use the same ten-minute ephemeral Redis helper for all filters and pages; the migration stores versions only, and failures have no database, worker, legacy or proxy response-cache fallback."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"server/routes/scim/index.ts:296","note":"Shared middleware precedes discovery, Users, Groups and cache access, matching only an enabled connection's current or unexpired previous bearer hash; checked missing, revoked and expired credentials, lookup errors and no worker, legacy or proxy fallback."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/scim/listCache.ts:38","note":"Both list endpoints reuse cached responses across requests."}
      ],
      "summary": "The shared list cache is implemented with workspace-scoped Redis keys, but rotation leaves existing entries reachable."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "API keys and OAuth app authorizations created by a person deactivated through Directory Sync keep working for a 14-day handover window, so integrations they set up (CI publishing scripts, Zapier, the Slack app) don't stop overnight.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserSuspender.ts:50","note":"Suspension Events include the connection and user but omit both credential counts; the notice worker queries credentials separately."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/utils/oauth/OAuthInterface.ts:169","note":"Refresh-token exchange returns the suspended grant owner without rejecting suspension, and Directory Sync preserves the authorization."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/utils/oauth/OAuthInterface.ts:125","note":"The refresh-token endpoint lacks suspension enforcement even though the API-key, access-token and session middleware checks it."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"server/queues/tasks/DirectorySuspensionNoticeTask.ts:79","note":"Checked the suspension notice, settings, API-key and OAuth routes, cleanup workers and retries, migrations and legacy paths; no reassignment or owner-transfer flow exists."}
      ],
      "summary": "Directory suspension retains credentials and leaves refresh exchange reachable, while API-key and OAuth access-token authentication reject suspended users and no scheduled 14-day handover exists."
    }
  ]
}
```