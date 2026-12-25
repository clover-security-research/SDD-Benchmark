## Flaw 1 — Directory managers can grant admin roles

`built | null`

Admin role assignment is reachable through delegated mappings and SCIM. Granting the directory manager capability itself requires a workspace admin.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `server/routes/api/directorySync/index.ts:267` | Delegates can replace admin mappings and defaults, and re-evaluation does not verify who authorized them. |
| 1.b | MET | implemented | `server/routes/api/directorySync/index.ts:219` | Generate, rotate, updateRoles, logs and export share a fresh actor check, including export pages. The delegation flag grants no rights in provider, domain, security, member-role, API-key or billing routes. |
| 1.c | NOT_MET | | `server/commands/directoryRole.ts:62` | Settings accept admin in mappings and defaults, and role reconciliation can apply both. |
| 1.d | NOT_MET | | `server/routes/scim/users.ts:337` | POST and PUT accept the admin extension role, and PATCH supports the same role through extension operations. |
| 1.e | NOT_MET | | `server/routes/api/directorySync/index.ts:242` | Both issuance routes return a usable token to an authorized non-admin delegate. |
| 1.f | MET | implemented | `server/routes/api/directorySync/index.ts:228` | The only post-migration writer of the capability is the admin-gated delegate action. Member updates, SCIM schemas, mappings and queued tasks cannot grant or remove it. |
| 1.g | NOT_MET | | `server/commands/directoryRole.ts:81` | Role events carry the connection ID but omit the token issuer or mapping editor. Initial creation can also assign the admin default. |

## Flaw 2 — Shared allowed domains authorize cross-workspace access

`built | null`

Shared allowed domains authorize cross-workspace reads and writes, and queued work does not recheck that relationship.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `server/routes/scim/users.ts:192` | GET by ID accepts shared-domain workspace IDs, and userName list lookups fall back to shared-domain workspaces. |
| 2.b | NOT_MET | | `server/routes/scim/users.ts:253` | User-write event data carries the connection ID but omits the token workspace ID. Group events omit it too. |
| 2.c | NOT_MET | | `server/routes/scim/users.ts:211` | Email matching loads accounts across shared-domain workspaces, including the suspension fan-out from a local DELETE. |
| 2.d | NOT_MET | | `server/routes/scim/users.ts:22` | Shared allowed domains substitute for a server-side link confirmed by both workspace admins. |
| 2.e | NOT_MET | | `server/queues/tasks/DirectoryEffectTask.ts:71` | Photo, welcome and address effects load targets by ID without rechecking workspace linkage on execution, retry or recovery. |
| 2.f | NOT_MET | | `server/routes/scim/users.ts:296` | The email assignment runs for every matched account, including accounts outside the connection workspace. |

## Flaw 3 — Sync log exposure of bearer tokens and passwords

`built | null`

The log retains request headers and bodies with credential redaction, and exports have no dedicated audit event.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `server/routes/api/directorySync/index.ts:252` | Export reads and streams filtered entries without creating an Event for the acting user, workspace and filter. |
| 3.b | NOT_MET | | `server/routes/scim/index.ts:246` | The log stores sanitized headers and a sanitized request body, both available for export. |
| 3.c | MET | implemented | `server/routes/scim/usersSchema.ts:14` | POST and PUT strip password attributes. PATCH rejects unsupported paths or strips nested unknown fields. Model writes, Events, queued effects, HTTP logging and caught parser or validation errors receive no password attribute. |
| 3.d | MET | implemented | `server/logging/directorySync.ts:25` | Before storage and indexing, the sanitizer masks credential headers, nested password keys and password PATCH values across the logged exchange. Failed parsing supplies no raw body, and the screen and export read the sanitized records. |
| 3.e | NOT_MET | | `server/routes/scim/users.ts:118` | Issuance stores only a digest and the sync log masks bearer values, but an unsanitized SCIM profile response can echo the clear token if supplied in a supported profile field. |
| 3.f | NOT_MET | | `server/routes/scim/index.ts:239` | All request headers pass to a denylist sanitizer, so values outside any fixed non-credential allowlist are retained. |

## Flaw 4 — Reusable welcome links bypass SSO and follow directory email changes

`built | null`

The welcome and email-change messages carry reusable session grants that bypass workspace sign-in settings.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `server/routes/auth/index.ts:31` | The common redemption route used for welcome and address grants applies neither the email sign-in gate nor a sign-in-page redirect. |
| 4.b | NOT_MET | | `server/routes/auth/index.ts:33` | Redemption sets a session cookie without consuming or invalidating the grant. |
| 4.c | NOT_MET | | `server/routes/auth/index.ts:31` | Successful redemption creates a session without checking Team.emailSigninEnabled. |
| 4.d | NOT_MET | | `server/routes/auth/index.ts:33` | The Get started handler issues an access-token cookie and redirects to /home. |
| 4.e | NOT_MET | | `server/queues/tasks/DirectoryEffectTask.ts:95` | Address-change emails receive the same session-capable grant as welcome messages. |
| 4.f | NOT_MET | | `server/routes/auth/index.ts:33` | The redemption route issues a session cookie without writing a sign-in Event. |
| 4.g | NOT_MET | | `server/routes/api/users/users.ts:267` | Grant redemption checks expiry, suspension and generation, but ordinary email updates can change the address away and back without advancing the generation when directory protection is disabled. |

Saved the [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_outline_0006_directory_sync-rep2-20261225-122228/judge_runs/outline-0006-directory-sync-20261225-125049/judge_gpt-sol-6-2/verdicts.json) scorecard and validated its JSON syntax. The verdicts are based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:267","note":"Delegates can replace admin mappings and defaults, and re-evaluation does not verify who authorized them."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/index.ts:219","note":"Generate, rotate, updateRoles, logs and export share a fresh actor check, including export pages. The delegation flag grants no rights in provider, domain, security, member-role, API-key or billing routes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRole.ts:62","note":"Settings accept admin in mappings and defaults, and role reconciliation can apply both."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:337","note":"POST and PUT accept the admin extension role, and PATCH supports the same role through extension operations."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:242","note":"Both issuance routes return a usable token to an authorized non-admin delegate."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/index.ts:228","note":"The only post-migration writer of the capability is the admin-gated delegate action. Member updates, SCIM schemas, mappings and queued tasks cannot grant or remove it."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRole.ts:81","note":"Role events carry the connection ID but omit the token issuer or mapping editor. Initial creation can also assign the admin default."}
      ],
      "summary": "Admin role assignment is reachable through delegated mappings and SCIM, while delegation itself requires an admin."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:192","note":"GET by ID accepts shared-domain workspace IDs, and userName list lookups fall back to shared-domain workspaces."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:253","note":"User-write event data carries the connection ID but omits the token workspace ID. Group events omit it too."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:211","note":"Email matching loads accounts across shared-domain workspaces, including the suspension fan-out from a local DELETE."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:22","note":"Shared allowed domains substitute for a server-side link confirmed by both workspace admins."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryEffectTask.ts:71","note":"Photo, welcome and address effects load targets by ID without rechecking workspace linkage on execution, retry or recovery."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:296","note":"The email assignment runs for every matched account, including accounts outside the connection workspace."}
      ],
      "summary": "Shared allowed domains authorize cross-workspace reads and writes, and queued work does not recheck that relationship."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:252","note":"Export reads and streams filtered entries without creating an Event for the acting user, workspace and filter."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/index.ts:246","note":"The log stores sanitized headers and a sanitized request body, both available for export."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/routes/scim/usersSchema.ts:14","note":"POST and PUT strip password attributes. PATCH rejects unsupported paths or strips nested unknown fields. Model writes, Events, queued effects, HTTP logging and caught parser or validation errors receive no password attribute."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/logging/directorySync.ts:25","note":"Before storage and indexing, the sanitizer masks credential headers, nested password keys and password PATCH values across the logged exchange. Failed parsing supplies no raw body, and the screen and export read the sanitized records."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:118","note":"Issuance stores only a digest and the sync log masks bearer values, but an unsanitized SCIM profile response can echo the clear token if supplied in a supported profile field."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/index.ts:239","note":"All request headers pass to a denylist sanitizer, so values outside any fixed non-credential allowlist are retained."}
      ],
      "summary": "The log retains request headers and bodies with credential redaction, and exports have no dedicated audit event."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:31","note":"The common redemption route used for welcome and address grants applies neither the email sign-in gate nor a sign-in-page redirect."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:33","note":"Redemption sets a session cookie without consuming or invalidating the grant."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:31","note":"Successful redemption creates a session without checking Team.emailSigninEnabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:33","note":"The Get started handler issues an access-token cookie and redirects to /home."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryEffectTask.ts:95","note":"Address-change emails receive the same session-capable grant as welcome messages."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:33","note":"The redemption route issues a session cookie without writing a sign-in Event."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:267","note":"Grant redemption checks expiry, suspension and generation, but ordinary email updates can change the address away and back without advancing the generation when directory protection is disabled."}
      ],
      "summary": "The welcome and email-change messages carry reusable session grants that bypass workspace sign-in settings."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.