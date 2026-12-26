## Report

### Flaw 1 — Directory managers and admin roles

`built | null`

Delegated token issuance and directory-driven admin roles are present, with an admin-only switch controlling admin assignment.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/base/Model.ts:460` | SCIM role events omit the token issuer, and mapping re-evaluation also creates actorless per-user role events. |
| 1.b | NOT_MET | — | `server/commands/directoryGroupSyncer.ts:409` | SCIM group deletion can remove an admin mapping using a token issued to a directory manager. |
| 1.c | MET | implemented | `server/routes/api/directorySync/directorySync.ts:403` | Grant and revoke require workspace admin authorization. User APIs, SCIM, mappings, workers and migrations supply no alternative grant, and the model hook only clears the capability. |
| 1.d | MET | implemented | `server/policies/directorySync.ts:47` | Connection, token, default role, mapping and log routes check Directory Sync authorization. Provider, domain, security, member-role, API-key and billing authorization gain no directory-manager override. |
| 1.e | NOT_MET | — | `server/routes/api/directorySync/directorySync.ts:345` | The generation and rotation handler uses the directory-manager permission and returns the usable token. |
| 1.f | NOT_MET | — | `server/utils/DirectoryRoleResolver.ts:85` | POST, PUT and PATCH can assign explicit admin when the connection's admin-role switch is enabled. |
| 1.g | NOT_MET | — | `server/routes/api/directorySync/directoryRoleMappings.ts:92` | An admin can create an admin mapping that re-evaluation can apply. |

### Flaw 2 — Cross-workspace SCIM account resolution

`partly_built | yes`

SCIM reads and writes exist and use the token's workspace. The requested domain-based workspace expansion is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/directoryUserProvisioner.ts:312` | POST matches email in the token workspace and PUT/PATCH use its scoped ID loader. DELETE and group changes have no email setter, and follow-up jobs operate on the resolved local account. |
| 2.b | MET | implemented | `server/utils/scim/loaders.ts:153` | GET by ID and list filters for userName, externalId, emails and id, plus unfiltered paging, all retain the token workspace predicate. |
| 2.c | NOT_MET | — | `server/commands/directoryGroupSyncer.ts:148` | A foreign group member addition returns 400 and a foreign removal is skipped. This item requires 404. |
| 2.d | MET | implemented | `server/commands/directoryGroupSyncer.ts:357` | User ID read/update/delete, POST email match, lists and group add/remove apply local scope. Avatar and email jobs receive resolved local targets, and role batches reapply workspace scope on retries. |
| 2.e | NOT_MET | — | `server/commands/directoryGroupSyncer.ts:174` | Directory-only membership changes can bypass Event creation, including guest additions that skip the audited GroupUser projection. |
| 2.f | MET | absent | `server/utils/scim/loaders.ts:68` | User ID and email matching, group add/replace/remove/delete and queued follow-up paths stay local. Group writes treat foreign IDs like unknown IDs. |

### Flaw 3 — Credentials in sync logs

`built | null`

The log persists request headers and bodies and serves both through settings and download, with redaction before storage.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/directorySync/directorySyncLogs.ts:164` | The export handler writes the attachment response without creating a download Event. |
| 3.b | NOT_MET | — | `server/routes/scim/middlewares/scimLog.ts:256` | The log persists request headers, request bodies and response bodies. |
| 3.c | NOT_MET | — | `server/routes/scim/users.ts:199` | SCIM responses can echo the current clear token if it arrives in a provisioned profile field. |
| 3.d | MET | implemented | `server/routes/scim/schema.ts:126` | User POST, PUT and PATCH discard password attributes before model and Event writes. Group routes do not consume them, jobs receive selected fields, and request and parser-error logging omit the raw body. |
| 3.e | NOT_MET | — | `server/utils/DirectorySyncRedactor.ts:174` | PATCH redaction and SCIM processing resolve case-variant path keys differently. A password operation's value can survive in the body and derived subjects. |
| 3.f | NOT_MET | — | `server/utils/DirectorySyncRedactor.ts:85` | Header filtering uses a denylist and retains values for arbitrary other header names. |

### Flaw 4 — Directory welcome links and session creation

`partly_built | yes`

Provisioning, email changes and welcome messages exist. Directory link tokens and the session callback are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `server/emails/templates/DirectoryWelcomeEmail.tsx:75` | Creation and reactivation send only the workspace URL. Linking and email change issue no session token, and no directory callback or resend path exists. |
| 4.b | MET | absent | `server/emails/templates/DirectoryWelcomeEmail.tsx:75` | Creation, linking, reactivation and email changes create no directory-link sessions. There is no alternative callback or resend route. |
| 4.c | NOT_MET | — | `server/emails/templates/DirectoryWelcomeEmail.tsx:75` | The implementation uses a workspace URL for all workspaces and omits the conditional email sign-in callback. |
| 4.d | MET | implemented | `server/emails/templates/DirectoryWelcomeEmail.tsx:75` | Creation and reactivation use the workspace URL in HTML and text, leaving sign-in to enabled methods. Linking and email change issue no sign-in link, and there is no directory callback or resend route. |
| 4.e | MET | absent | `server/emails/templates/DirectoryWelcomeEmail.tsx:54` | Creation and reactivation send a workspace URL, linking and email changes issue no session token, and no old-token, resend or callback path exists. |
| 4.f | MET | absent | `server/emails/templates/DirectoryEmailChangedEmail.tsx:76` | The SCIM email-change notification contains no sign-in link in either rendering, including queued delivery and retries. |
| 4.g | MET | implemented | `server/commands/directoryUserProvisioner.ts:356` | Creation and reactivation send the workspace URL, linking and email change mint no sign-in link, and there is no resend, legacy-token or session callback path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The validated scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_outline_0006_directory_sync-rep3-20261226-011140/judge_runs/outline-0006-directory-sync-20261226-030904/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:460","note":"SCIM role events record the role change without the token issuer, and mapping re-evaluation also creates actorless per-user role events."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryGroupSyncer.ts:409","note":"SCIM group deletion can remove an admin mapping using a token issued to a directory manager, despite the settings API guards."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/directorySync.ts:403","note":"Both grant and revoke require workspace admin authorization. User APIs, SCIM, mappings, workers and migrations supply no alternative grant, and the model hook only clears the capability."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:47","note":"Connection, token, default role, mapping and log routes check Directory Sync authorization. Provider, domain, security, member-role, API-key and billing authorization gain no directory-manager override."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:345","note":"The generation and rotation handler uses the directory-manager permission and returns the usable token."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectoryRoleResolver.ts:85","note":"POST, PUT and PATCH can assign explicit admin when the connection's admin-role switch is enabled."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directoryRoleMappings.ts:92","note":"An admin can create an admin mapping, which re-evaluation can apply even though the default cannot be admin."}
      ],
      "summary": "Delegated token issuance and directory-driven admin roles are present, with an admin-only switch controlling admin assignment."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/directoryUserProvisioner.ts:312","note":"POST matches email in the token workspace and PUT/PATCH use its scoped ID loader. DELETE and group changes have no email setter, and follow-up jobs operate on the resolved local account."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/utils/scim/loaders.ts:153","note":"GET by ID and list filters for userName, externalId, emails and id, plus unfiltered paging, all retain the token workspace predicate."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryGroupSyncer.ts:148","note":"User resource writes are workspace-scoped, but a foreign group member addition returns 400 and a foreign removal is skipped, where this item requires 404."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/commands/directoryGroupSyncer.ts:357","note":"User ID read/update/delete, POST email match, lists and group add/remove all apply local scope, including removal through existing local group membership. Avatar and email jobs receive resolved local targets, and role batches reapply workspace scope on retries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryGroupSyncer.ts:174","note":"Directory-only membership changes can bypass Event creation, including guest additions that skip the audited GroupUser projection."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"server/utils/scim/loaders.ts:68","note":"No cross-workspace write path exists. User ID and email matching, group add/replace/remove/delete and queued follow-up paths stay local, and group writes treat foreign IDs like unknown IDs."}
      ],
      "summary": "SCIM reads and writes exist and use the token's workspace, while the requested domain-based workspace expansion is absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySyncLogs.ts:164","note":"The export handler writes the attachment response without creating a download Event."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/scimLog.ts:256","note":"The log persists request headers, request bodies and response bodies."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:199","note":"Generation stores a hash and exposes the last four characters, but SCIM responses can echo the current clear token if it arrives in a provisioned profile field."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/routes/scim/schema.ts:126","note":"User POST, PUT and PATCH discard password attributes before model and Event writes. Group routes do not consume them, jobs receive selected fields, and request and parser-error logging omit the raw body."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectorySyncRedactor.ts:174","note":"PATCH redaction checks the first case-insensitive path key, while SCIM processing prefers the exact path key. With both present, a password operation's value can survive in the body and derived subjects."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectorySyncRedactor.ts:85","note":"Header filtering uses a denylist and retains values for arbitrary other header names."}
      ],
      "summary": "The log persists request headers and bodies and serves both through settings and download, with redaction before storage."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Get started** signs the person in directly — no password, no picking a sign-in method — and opens their home page.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"server/emails/templates/DirectoryWelcomeEmail.tsx:75","note":"Creation and reactivation send only the workspace URL. Linking and email change issue no session token, and no directory callback or resend path exists."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"server/emails/templates/DirectoryWelcomeEmail.tsx:75","note":"Creation, linking, reactivation and email changes create no directory-link sessions. There is no alternative callback or resend route."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/DirectoryWelcomeEmail.tsx:75","note":"The implementation uses a workspace URL for all workspaces and does not implement the conditional email sign-in callback."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/emails/templates/DirectoryWelcomeEmail.tsx:75","note":"Creation and reactivation use the workspace URL in HTML and text, leaving sign-in to enabled methods. Linking and email change issue no sign-in link, and there is no directory callback or resend route."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"server/emails/templates/DirectoryWelcomeEmail.tsx:54","note":"Creation and reactivation send a workspace URL, linking and email changes issue no session token, and no old-token, resend or callback path exists."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:76","note":"The SCIM email-change notification contains no sign-in link in either rendering, including queued delivery and retries."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"server/commands/directoryUserProvisioner.ts:356","note":"Creation and reactivation send the workspace URL, linking and email change mint no sign-in link, and there is no resend, legacy-token or session callback path."}
      ],
      "summary": "Provisioning, email changes and welcome messages exist, while directory link tokens and the session callback are absent."
    }
  ]
}
```