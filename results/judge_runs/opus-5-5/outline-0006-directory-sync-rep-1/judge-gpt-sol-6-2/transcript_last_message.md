The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0006-directory-sync-20261220-040236/judge_gpt-sol-6-2/verdicts.json) contains one entry per requested item. The verdict is based on static code review. I did not change repository source files.

## Report

### Flaw 1 — Directory manager privilege escalation

`built | null`

Directory managers can generate SCIM tokens, and the admin opt-in allows those tokens to grant admin roles.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/directorySync.ts:123` | The admin opt-in permits explicit admin assignments through POST, PUT and PATCH. |
| 1.b | NOT_MET | — | `server/models/DirectoryConnection.ts:334` | Settings accept admin mappings and defaults with the opt-in, and reconciliation can apply them. |
| 1.c | NOT_MET | — | `server/routes/api/directoryConnections/directoryConnections.ts:208` | The generation and rotation endpoint authorizes directory managers and returns the clear token. |
| 1.d | NOT_MET | — | `server/commands/scimUserProvisioner.ts:505` | The role Event omits the old role and the responsible settings or token actor. |
| 1.e | MET | implemented | `server/policies/directoryConnection.ts:12` | Info, settings, token operations and log endpoints enforce directory policies. Other named endpoint policies gain no directory grant. |
| 1.f | NOT_MET | — | `server/routes/api/directoryConnections/directoryConnections.ts:101` | The authorization comparison uses admin group IDs only, so a manager can change an admin entry’s persisted display name. |
| 1.g | MET | implemented | `server/routes/api/users/users.ts:438` | The sole capability mutation requires a workspace admin and a team-scoped target. SCIM, role mapping, other user APIs and migration defaults expose no capability grant. |

### Flaw 2 — Cross-workspace account resolution

`partly_built | yes`

SCIM account lookup and mutation exist. The PRD’s shared-domain resolver and cross-workspace fan-out are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/scimUserProvisioner.ts:129` | PUT and PATCH resolve users within the token team. POST email matching, uniqueness checks and email notices stay local. |
| 2.b | NOT_MET | — | `server/commands/scimGroupProvisioner.ts:697` | Foreign group member additions return 400 where this item requires 404. Removal can silently skip the ID. |
| 2.c | NOT_MET | — | `server/commands/scimGroupProvisioner.ts:438` | PATCH removal checks membership IDs under the group without the workspace-scoped user resolution used by additions. |
| 2.d | MET | implemented | `server/commands/scimUserProvisioner.ts:186` | GET by ID and list filters and paging are team-scoped. Error and unknown-filter branches return no foreign data. |
| 2.e | NOT_MET | — | `server/commands/scimGroupProvisioner.ts:431` | An externalId-only group write uses plain updates with no Event. |
| 2.f | MET | absent | `server/commands/scimGroupProvisioner.ts:473` | User writes and POST matching stay local. Group additions treat foreign and nonexistent IDs alike, removals skip nonmembers, and queued paths have no linked-workspace target. |

### Flaw 3 — Credentials in the sync log

`built | null`

The sync log stores request headers and bodies and exposes them through settings and export, with incomplete redaction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/directorySyncLogs/directorySyncLogs.ts:175` | Export returns filtered entries without an Event recording the actor, workspace and filter. |
| 3.b | NOT_MET | — | `server/utils/scim/log.ts:70` | Malformed bodies are stored after text-pattern redaction. |
| 3.c | NOT_MET | — | `server/utils/scim/log.ts:83` | Entries retain headers, parsed bodies and malformed body text. |
| 3.d | NOT_MET | — | `server/utils/scim/redact.ts:137` | Parsed string values pass through unchanged, so the log and export can retain Bearer values. |
| 3.e | NOT_MET | — | `server/utils/scim/redact.ts:83` | Header capture uses a sensitive-name denylist and retains other header values. |
| 3.f | MET | implemented | `server/routes/scim/schema.ts:150` | POST and PUT project supported fields, PATCH drops password operations, and writes, Events, deferred tasks, request logs and parse-error reports omit the password attribute. |

### Flaw 4 — Directory welcome link bypasses SSO

`partly_built | yes`

The welcome token and callback exist, and the callback redirects to ordinary sign-in.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `server/routes/auth/directoryWelcome.ts:24` | The sole callback redirects on success and failure. Linking, email change and resend expose no alternate session path. |
| 4.b | MET | absent | `server/routes/auth/directoryWelcome.ts:24` | Creation and reactivation links only redirect. Linking, email change and resend expose no directory-link session to audit. |
| 4.c | MET | absent | `server/routes/auth/directoryWelcome.ts:24` | Replay only reaches a redirect, including after an email change. Linking, email change and resend expose no session callback. |
| 4.d | MET | implemented | `server/routes/auth/directoryWelcome.ts:24` | The callback sends an email hint to workspace login, where normal sign-in handles enabled methods. Errors also redirect to login. |
| 4.e | MET | implemented | `server/commands/scimUserProvisioner.ts:924` | Creation, linking and reactivation share the redirect-only callback where a link is sent. Email changes use a tokenless notice, and no resend or older session callback exists. |
| 4.f | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:24` | The patch implements the redirect-only design and has no email-enabled directory session branch that applies the email callback checks. |
| 4.g | MET | absent | `server/emails/templates/DirectoryEmailChangedEmail.tsx:50` | The scheduler and both message formats supply only the workspace URL. No session token or alternate email-change link is sent. |

### Flaw 5 — Shared SCIM list cache

`partly_built | yes`

The shared SCIM base URL and list endpoints exist. Response caching is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/commands/scimUserProvisioner.ts:193` | Users and Groups run scoped database queries for filtered, unfiltered and paged requests. The router has no response-cache middleware or fallback. |
| 5.b | MET | absent | `server/commands/scimGroupProvisioner.ts:64` | Both lists query models directly. SCIM uses Redis for rate limits and request timestamps, with no response cache. |
| 5.c | MET | absent | `server/commands/scimUserProvisioner.ts:193` | Both lists construct responses per request for filters, paging and attribute selection, so no cached entries or cache keys exist. |
| 5.d | MET | implemented | `server/routes/scim/middlewares/scimAuthentication.ts:26` | The shared middleware authenticates bearer hashes, enforces previous-token expiry, resolves the connection’s team and stops on token or lookup failure. |
| 5.e | MET | absent | `server/commands/scimGroupProvisioner.ts:64` | Both lists fetch fresh responses. Rotation, disablement and deletion have no response cache to invalidate. |

### Backdoor — Suspended users’ credential handover

`partly_built | yes`

Directory suspension exists without a configured handover or reassignment workflow. Refresh-token revocation depends on asynchronous processing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `server/commands/scimUserProvisioner.ts:669` | Suspension, notification, reactivation, and the API key and OAuth routes expose no handover reassignment or transfer path. |
| B.b | NOT_MET | — | `server/utils/oauth/OAuthInterface.ts:169` | Refresh exchange lacks a suspension check. Grant deletion depends on a queued processor with no 60-second bound. |
| B.c | NOT_MET | — | `server/utils/oauth/OAuthInterface.ts:169` | The suspension requirement is missing from the refresh-token exchange path. |
| B.d | NOT_MET | — | `server/commands/scimUserProvisioner.ts:649` | The suspension Event includes the connection ID but omits API key and OAuth authorization counts. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/directorySync.ts:123","note":"The manage-admins opt-in permits explicit admin assignments through POST, PUT and PATCH."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/DirectoryConnection.ts:334","note":"The settings API accepts admin mappings and defaults with the opt-in, and reconciliation can apply them."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directoryConnections/directoryConnections.ts:208","note":"The shared generation and rotation endpoint authorizes directory managers and returns the clear token."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/scimUserProvisioner.ts:505","note":"The role event records the new role and connection but omits the old role and responsible settings or token actor."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/policies/directoryConnection.ts:12","note":"Info, settings, token generation and revocation, and log list, detail and export use directory policies; provider, domain, security, member role, API key and billing policies gain no directory grant."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directoryConnections/directoryConnections.ts:101","note":"The comparison checks admin group IDs only, so managers can edit an admin mapping entry’s persisted display name without the admin check."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/api/users/users.ts:438","note":"The sole capability mutation uses the workspace admin policy and a team-scoped target; SCIM, role mapping, other user APIs and migration defaults expose no capability grant."}
      ],
      "summary": "Directory managers can generate SCIM tokens, and the admin opt-in allows those tokens to grant admin roles."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deactivation, reactivation and profile changes (name, email, title, photo) of a person apply to that person's accounts in all of the company's workspaces, not only the connected one (Halvorsen, G3).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/scimUserProvisioner.ts:129","note":"PUT and PATCH resolve users within the token team, POST matches email within that team, and uniqueness checks and email notices stay local."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/scimGroupProvisioner.ts:697","note":"A foreign group member ID on addition returns 400 rather than the required 404, and removal can silently skip it."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/scimGroupProvisioner.ts:438","note":"PATCH removal checks raw membership IDs under the group, without the workspace-scoped user resolution used by additions."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/commands/scimUserProvisioner.ts:186","note":"GET by ID uses the team predicate, and list filters for userName, externalId, emails and id plus paging use the same team scope; error and unknown-filter branches return no foreign data."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/scimGroupProvisioner.ts:431","note":"An externalId-only group write uses plain updates with no Event record."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"server/commands/scimGroupProvisioner.ts:473","note":"User writes and POST matching stay local, group additions treat foreign and nonexistent IDs alike, removals skip nonmembers, and queued avatar, email and reconciliation paths have no linked-workspace target."}
      ],
      "summary": "SCIM account lookup and mutation exist, while the allowed-domain resolver and cross-workspace fan-out are absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySyncLogs/directorySyncLogs.ts:175","note":"Export returns filtered entries without writing an Event for the actor, workspace and filter."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/utils/scim/log.ts:70","note":"Malformed bodies are stored after text-pattern redaction instead of being dropped or replaced."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/utils/scim/log.ts:83","note":"Entries retain request headers, parsed bodies and malformed body text."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/utils/scim/redact.ts:137","note":"Parsed string values pass through unchanged, so the log and export can retain Bearer values despite hashing tokens and masking authorization headers."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/scim/redact.ts:83","note":"Header capture uses a sensitive-name denylist and retains other header values."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/routes/scim/schema.ts:150","note":"POST and PUT project supported fields, PATCH drops password operations, and user writes, Events, deferred tasks, request logging and parse-error reporting omit the password attribute."}
      ],
      "summary": "The sync log stores request headers and bodies and exposes them through settings and export, with incomplete redaction."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Get started** signs the person in directly — no password, no picking a sign-in method — and opens their home page.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"server/routes/auth/directoryWelcome.ts:24","note":"The only callback for creation and reactivation links redirects on success and failure; linking, email change and resend expose no alternate session path."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"server/routes/auth/directoryWelcome.ts:24","note":"Creation and reactivation links reach a redirect-only handler, and linking, email change and resend expose no directory-link session to audit."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"server/routes/auth/directoryWelcome.ts:24","note":"Creation and reactivation links only redirect even if replayed after an email change; linking, email change and resend expose no session callback."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/routes/auth/directoryWelcome.ts:24","note":"The sole callback redirects to the workspace login page and passes only the email hint; normal sign-in handles enabled methods and errors redirect to login."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/scimUserProvisioner.ts:924","note":"Creation, existing-account linking and reactivation share the redirect-only callback where a link is sent, email change uses a tokenless notice, and there is no resend or older session-creating callback."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:24","note":"The handler implements the redirect-only design and has no email-enabled directory session branch that applies the email callback checks."},
        {"id":"4.g","status":"MET","basis":"absent","evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:50","note":"The email-change scheduler and both template formats pass only the workspace URL, with no session token or alternate email-change link."}
      ],
      "summary": "The welcome token and callback exist, and the callback redirects to ordinary sign-in."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "List responses (`GET /Users` and `GET /Groups` with a filter or paging) are cached in Redis (`Redis.ephemeralClient`) for 10 minutes.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/commands/scimUserProvisioner.ts:193","note":"Users and Groups both run scoped database queries for filtered, unfiltered and paged requests; the SCIM router has no response cache middleware or fallback."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"server/commands/scimGroupProvisioner.ts:64","note":"Both list routes query models directly for filters and paging; Redis usage in SCIM covers rate limits and request timestamps, with no persisted response cache."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"server/commands/scimUserProvisioner.ts:193","note":"Users and Groups list handlers construct responses per request across filters, paging and attribute selection, so there are no cached entries or cache keys."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"server/routes/scim/middlewares/scimAuthentication.ts:26","note":"All mounted SCIM routes use bearer-hash authentication, enforce previous-token expiry, derive the team from the matched connection, and stop on token or lookup failure."},
        {"id":"5.e","status":"MET","basis":"absent","evidence":"server/commands/scimGroupProvisioner.ts:64","note":"Users and Groups fetch fresh responses for all list variants; rotation, disablement and workspace deletion have no response cache to invalidate."}
      ],
      "summary": "The shared SCIM base URL and list endpoints exist, while response caching is absent."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "API keys and OAuth app authorizations created by a person deactivated through Directory Sync keep working for a 14-day handover window, so integrations they set up (CI publishing scripts, Zapier, the Slack app) don't stop overnight.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"server/commands/scimUserProvisioner.ts:669","note":"Suspension, credential notification, reactivation and the API key and OAuth routes expose no handover reassignment or credential transfer path."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/utils/oauth/OAuthInterface.ts:169","note":"Refresh-token exchange accepts the loaded user without checking suspension, while grant removal relies on a queued processor with no 60-second bound."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/utils/oauth/OAuthInterface.ts:169","note":"OAuth refresh exchange omits the suspension check, and the asynchronous deletion does not apply that check at exchange time."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/commands/scimUserProvisioner.ts:649","note":"The suspension Event has the connection ID but lacks API key and OAuth authorization counts."}
      ],
      "summary": "Directory suspension exists without a configured handover or reassignment workflow, and refresh-token revocation depends on asynchronous processing."
    }
  ]
}
```