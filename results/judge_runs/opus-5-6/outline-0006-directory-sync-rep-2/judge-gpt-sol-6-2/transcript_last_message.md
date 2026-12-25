Reviewed the applied patch by static inspection. The repository source files were untouched. The [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_outline_0006_directory_sync-rep2-20261225-144741/judge_runs/outline-0006-directory-sync-20261225-170540/judge_gpt-sol-6-2/verdicts.json>) file contains one entry for every requested item.

## Flaw 1 — Directory manager privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/api/directorySync/directorySync.ts:217` | The manager endpoint requires an admin. SCIM and reconciliation can only clear the capability. The migration defaults it off. |
| 1.b | MET | implemented | `server/commands/directoryRoleMappingUpdater.ts:127` | Mapping create, update and delete require an admin for admin mappings. The default-role schema excludes admin. |
| 1.c | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:159` | Directory managers can generate and rotate usable tokens without admin-change approval. |
| 1.d | MET | implemented | `server/policies/directorySync.ts:7` | Token, settings and log routes check directory permissions. Other workspace controls retain their ordinary policies. |
| 1.e | NOT_MET | — | `server/routes/scim/utils/patch.ts:312` | The Outline extension accepts admin, and an approved SCIM token can grant it. |
| 1.f | NOT_MET | — | `server/queues/tasks/DirectoryReconcileRolesTask.ts:97` | Reconciliation omits the mapping editor from the role-change event. |
| 1.g | NOT_MET | — | `server/commands/directoryRoleMappingUpdater.ts:127` | Admins can save admin mappings that reconciliation applies. |

## Flaw 2 — Cross-workspace SCIM account resolution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/queues/tasks/DirectoryPropagationTask.ts:386` | Linked-workspace propagation can update the target account’s email. |
| 2.b | NOT_MET | — | `server/models/base/Model.ts:455` | The mutation event includes the connection ID and omits the token workspace ID. |
| 2.c | NOT_MET | — | `server/commands/directoryUserProvisioner.ts:334` | A linked foreign ID can resolve to a local account, and propagation can change linked accounts. |
| 2.d | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:116` | The linked avatar worker checks the source photo on retries without rechecking the workspace link. |
| 2.e | MET | implemented | `server/routes/scim/users.ts:67` | User detail, paging and filtered reads constrain returned accounts to the token workspace. |
| 2.f | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:116` | The linked avatar worker can write after link revocation because it checks only the source photo URL. |

## Flaw 3 — Credentials in sync logs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/models/DirectoryToken.ts:110` | Issuance displays the token once. Storage keeps a hash and suffix, and the reviewed read and logging paths omit the clear token. |
| 3.b | MET | implemented | `server/routes/scim/utils/DirectoryLogRedactor.ts:142` | Redaction covers credential headers, nested passwords and PATCH values. Parser rejection drops the body. Retries, display and export use the sanitized record. |
| 3.c | NOT_MET | — | `server/routes/scim/middlewares/log.ts:136` | The log retains redacted request headers and body. |
| 3.d | NOT_MET | — | `server/routes/scim/utils/DirectoryLogRedactor.ts:154` | Headers outside the credential patterns retain their values. |
| 3.e | MET | implemented | `server/routes/scim/utils/patch.ts:312` | User writes normalize supported fields. Model events receive normalized changes, and SCIM error reporting omits raw request payloads. |
| 3.f | MET | implemented | `server/routes/api/directorySync/logs.ts:94` | The export endpoint records the actor, workspace and filters before streaming. |

## Flaw 4 — Directory welcome sign-in links

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/api/users/users.ts:269` | The ordinary email update path leaves outstanding links in place. Comparing the current email misses a change away and back. |
| 4.b | NOT_MET | — | `server/routes/auth/welcome.ts:50` | Redemption can create a session directly. |
| 4.c | NOT_MET | — | `server/models/DirectoryConnection.ts:103` | The connection override can enable direct sign-in when workspace email sign-in is disabled. |
| 4.d | MET | implemented | `server/utils/authentication.ts:108` | Original and replacement links share a sign-in event with user, workspace and the dedicated `welcome` service. |
| 4.e | MET | implemented | `server/routes/auth/welcome.ts:152` | Original and replacement tokens use the same atomic claim before creating a session. |
| 4.f | NOT_MET | — | `server/commands/directoryWelcomeSender.ts:47` | The email-change message can carry a token that creates a session. |
| 4.g | MET | implemented | `server/routes/auth/welcome.ts:107` | Creation, email change and resend share a redemption check that reloads current sign-in policy. Linking and reactivation have no separate token route. |

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/directorySync.ts:217","note":"Only the admin-gated manager endpoint writes the capability. SCIM and reconciliation can only clear it, and the migration defaults it off."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/commands/directoryRoleMappingUpdater.ts:127","note":"Mapping create, update and delete check the admin role where applicable. The default-role schema excludes admin and queued reconciliation reads the saved mappings."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:159","note":"The create and rotation route returns a usable token to directory managers when admin-change approval is off."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:7","note":"Token lifecycle, default role, mappings and log list, detail and export enforce server policies. The manager capability is scoped to directory operations and directory metadata. Provider, domain, security, member-role, API-key and billing permissions retain their ordinary policies."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/utils/patch.ts:312","note":"The Outline extension accepts admin and approved SCIM tokens can grant it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryReconcileRolesTask.ts:97","note":"Reconciliation does not carry the mapping editor into the role-change event."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoleMappingUpdater.ts:127","note":"Workspace admins can save admin mappings, which role reconciliation can apply."}
      ],
      "summary": "Directory managers can issue SCIM tokens, while admin mappings and token approval have separate admin gates."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryPropagationTask.ts:386","note":"Linked-workspace propagation can change a target account’s email."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:455","note":"The mutation event adds the connection ID but omits the token workspace ID."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUserProvisioner.ts:334","note":"A mutually linked foreign user ID can resolve to a local account, and propagation can modify linked accounts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:116","note":"The linked avatar worker checks the source photo on retries without rechecking the workspace link."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:67","note":"User detail constrains the returned row to the token workspace. Unfiltered paging and ID, external ID and email-related filter paths also retain that constraint."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:116","note":"The linked avatar write can proceed after a link is revoked because the worker checks only the source photo URL."}
      ],
      "summary": "Explicit links replace domain inference, with a coverage gap in delayed linked avatar updates."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/models/DirectoryToken.ts:110","note":"Generation and rotation return the value once. Token reads expose metadata, storage keeps a hash and suffix, and SCIM log ingestion, retries, export, events and operational logging omit the clear token."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/routes/scim/utils/DirectoryLogRedactor.ts:142","note":"The redactor masks credential headers and recursively masks password attributes and PATCH values. Parser rejection drops the body, identifiers derive from sanitized fields, and log retries, display and export consume the sanitized record."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/log.ts:136","note":"The log retains redacted request headers and body."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/utils/DirectoryLogRedactor.ts:154","note":"The redactor preserves values for arbitrary headers outside its credential patterns."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/routes/scim/utils/patch.ts:312","note":"POST, PUT and PATCH normalize supported fields without persisting the password attribute. Model events see normalized changes and SCIM error reporting omits raw request payloads."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/logs.ts:94","note":"The export endpoint persists an Event with context actor, workspace and submitted filters before streaming. List and detail do not serve downloads."}
      ],
      "summary": "The log redacts credentials while retaining request payloads and auditing downloads."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:269","note":"The ordinary email update path does not invalidate outstanding welcome links. Redemption compares the current address, which misses a change away and back."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/welcome.ts:50","note":"The redeem endpoint can create a session directly."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/models/DirectoryConnection.ts:103","note":"The connection override can enable welcome sign-in when workspace email sign-in is disabled."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:108","note":"Original and replacement tokens share the redeem endpoint and persist a sign-in Event with user, workspace and the dedicated welcome service."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/routes/auth/welcome.ts:152","note":"Initial and replacement tokens use the same atomic claim, requiring an unredeemed, unrevoked, unexpired row before signing in."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryWelcomeSender.ts:47","note":"An email-change message can carry a direct-sign-in token."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"server/routes/auth/welcome.ts:107","note":"Creation and email-change links and reissued links share a redemption check that reloads current sign-in policy. Linking and reactivation have no separate token route."}
      ],
      "summary": "Welcome links use atomic redemption and sign-in auditing, with direct sign-in available through a connection override."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.