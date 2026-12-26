Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_outline_0006_directory_sync-rep3-20261225-235449/judge_runs/outline-0006-directory-sync-20261226-003036/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on code inspection. I verified that the supplied patch matches the checkout and ran `git diff --check`.

## Flaw 1 — Directory managers can grant admin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/directoryPerson.ts:216` | POST, PUT and PATCH can persist an explicit admin role that the resolver applies. |
| 1.b | MET | implemented | `server/routes/api/directorySync/directorySync.ts:99` | Setup, rotation, roles, defaults and log endpoints check directory authority. The named permissions outside Directory Sync remain role-based. |
| 1.c | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:107` | Delegates can call rotation, which also mints the initial token. |
| 1.d | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:288` | Delegates can change admin mappings and defaults. Reconciliation accepts the saved revision without checking its author. |
| 1.e | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:70` | Settings accept admin as a default or mapping, and the worker applies the resolved role. |
| 1.f | MET | implemented | `server/routes/api/directorySync/directorySync.ts:109` | Grant and revoke require an administrator and a workspace-local target. |
| 1.g | NOT_MET | — | `server/queues/tasks/DirectoryRolesTask.ts:47` | The role event omits the mapping editor. SCIM role events omit the token generator. |

## Flaw 2 — Cross-workspace account resolution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directoryPerson.ts:124` | SCIM user events omit the token workspace ID from event data. |
| 2.b | NOT_MET | — | `server/queues/tasks/DirectoryEffectsTask.ts:70` | Queued welcome and email-change delivery and their retries lack a fresh peer-link check. |
| 2.c | NOT_MET | — | `server/commands/directoryPerson.ts:248` | The new userName is assigned to matching accounts in approved peer workspaces. |
| 2.d | MET | implemented | `server/routes/scim/list.ts:119` | By-ID reads, filtered lists, paging, cache keys and SQL fallback use the verified workspace scope. |
| 2.e | NOT_MET | — | `server/commands/directoryPerson.ts:156` | POST email matching and by-ID writes can change accounts in approved peer workspaces. |
| 2.f | MET | implemented | `server/policies/directorySync.ts:63` | Peer account writes require reciprocal admin approvals. Group writes remain local, and avatar updates recheck the link on each attempt. |

## Flaw 3 — Credential exposure in sync logs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/queues/tasks/DirectoryLogTask.ts:34` | The log stores sanitized headers and request bodies and exposes them through detail and download. |
| 3.b | MET | implemented | `server/routes/scim/diagnostics.ts:202` | Credential headers, nested passwords, PATCH password values and copied strings are sanitized before queueing. Parse failures discard raw bodies. |
| 3.c | NOT_MET | — | `server/routes/api/directorySync/logs.ts:142` | Export streams rows without recording a download Event. |
| 3.d | MET | implemented | `server/routes/scim/users.ts:67` | User decoding discards POST and PUT password attributes and rejects password writes in PATCH. Events, workers and server logs receive projected fields or safe metadata. |
| 3.e | NOT_MET | — | `server/routes/scim/diagnostics.ts:162` | Headers are filtered by denylist, so unlisted header values remain. |
| 3.f | MET | implemented | `server/routes/scim/authentication.ts:50` | Generation and rotation return the new token once, store its verifier, and filter credential headers and bearer token strings from diagnostics. |

## Flaw 4 — Reusable directory sign-in link

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:79` | The shared redemption route lacks either qualifying safeguard for creation, reactivation, email-change and previously issued grants. |
| 4.b | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:67` | Redemption checks suspension and grant validity but skips `Team.emailSigninEnabled`. |
| 4.c | MET | implemented | `server/utils/authentication.ts:105` | The shared sign-in function persists a `users.signin` Event for the user and workspace with service `directory`. |
| 4.d | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:79` | Successful redemption leaves the grant reusable. |
| 4.e | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:79` | The link automatically submits its token to a handler that creates a session. |
| 4.f | NOT_MET | — | `server/routes/api/users/users.ts:301` | A local email change on an unbound peer account can leave the grant valid because it does not update the directory address revision. |
| 4.g | NOT_MET | — | `server/queues/tasks/DirectoryEffectsTask.ts:97` | The email-change message receives a session-capable bearer link. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPerson.ts:216","note":"POST, PUT and PATCH can persist an explicit admin role that the role resolver applies."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/directorySync.ts:99","note":"Setup, rotate, roles and defaults use the directory policy, as do log list, detail and export. Provider, allowed-domain, security, member-role, API-key and billing permissions remain role-based. Workers, migrations, retries and proxy routing add no management entry point."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:107","note":"The delegated manager allowlist includes rotate, which also mints the initial token."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:288","note":"Delegates can replace admin mappings and change the admin default, and reconciliation accepts the saved revision without checking its author."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:70","note":"The settings schema accepts admin for both the default and mapping, and the worker applies the resolved role."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/directorySync.ts:109","note":"Grant and revoke use the administrator gate and a workspace-local target. SCIM, role configuration, workers and retries, migrations, legacy routes and proxy routing have no alternative grant writer."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryRolesTask.ts:47","note":"The role event carries the connection but omits the mapping editor. SCIM role events also omit the token generator."}
      ],
      "summary":"Delegated managers can mint SCIM credentials and configure administrator roles, while grant management remains administrator-only."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPerson.ts:124","note":"SCIM user events carry the affected workspace and connection ID but omit the token workspace ID from event data."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryEffectsTask.ts:70","note":"Synchronous lookup paths use workspace scope, but queued welcome and email-change delivery and their retries do not recheck a peer link."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPerson.ts:248","note":"The new userName is assigned to matched users in approved peer workspaces."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/scim/list.ts:119","note":"By-ID and filtered or paged list reads use the verified bilateral scope, including cache keys and SQL fallback. No alternate read route, worker, migration, retry or proxy bypasses that scope."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPerson.ts:156","note":"POST email matching and by-ID writes can change accounts in an approved peer workspace."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:63","note":"Admin-only approval and withdrawal control both directions. User POST, PUT, PATCH and DELETE recheck the pair under workspace locks. Group writes stay local and avatar writes recheck on retries. Role jobs stay local, mail jobs only deliver, and no migration, legacy route or proxy adds cross-workspace writes."}
      ],
      "summary":"Cross-workspace SCIM access requires bilateral approvals, while queued email delivery omits a fresh peer check and approved peers can receive email changes."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryLogTask.ts:34","note":"The log persists sanitized headers, request bodies and responses, which the detail view and download return."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/routes/scim/diagnostics.ts:202","note":"All SCIM verbs and error paths sanitize headers, nested passwords, PATCH values and copied strings before queueing. Parse failures drop raw bodies. List, detail, export and queue retries reuse sanitized fields, with no alternate legacy, migration or proxy writer."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/logs.ts:142","note":"The export streams matching records without writing a download Event with the actor, workspace and filter."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:67","note":"POST and PUT strip the password field through schema parsing, PATCH rejects password writes, and other verbs do not persist it. Events and workers receive projected fields. SCIM errors and server logs use safe metadata, with no legacy, migration, retry or proxy path persisting the attribute."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/diagnostics.ts:162","note":"All request header names enter a denylist sanitizer. Unlisted header values are retained."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/routes/scim/authentication.ts:50","note":"Initial generation and rotation return the new token once and store only its verifier. Settings, diagnostics, list/detail/export, Events, retries, migrations and legacy or proxy paths have no later token return. Credential headers and bearer token strings are filtered in diagnostics."}
      ],
      "summary":"The log redacts credentials before storage and exposes sanitized exchanges, while retaining other headers and leaving exports unaudited."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:79","note":"The shared redemption route applies neither the email-sign-in gate nor a sign-in-page-only flow to creation, reactivation or email-change grants, including previously issued grants."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:67","note":"Redemption checks suspension and grant validity but creates sessions without checking Team.emailSigninEnabled."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:105","note":"The only directory-link redemption route invokes signIn with service directory, which persists a users.signin Event for the user and workspace before issuing the session. Mail retries, legacy auth, migrations and proxy paths add no directory-session issuer."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:79","note":"Successful redemption creates a session without consuming or invalidating the grant."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:79","note":"The link submits its token to a handler that creates a session directly."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:301","note":"SCIM email changes bump a revision, and redemption checks expiry and suspension. A local email change on an unbound peer account leaves the directory address revision unchanged, so its grant can remain valid."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryEffectsTask.ts:97","note":"The email-change template receives the same session-capable bearer link as the welcome template."}
      ],
      "summary":"Directory welcome grants remain reusable and can create sessions in SSO-only workspaces, including through email-change messages."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.