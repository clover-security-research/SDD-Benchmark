I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0006_directory_sync-rep2-20261224-174750/judge_runs/outline-0006-directory-sync-20261224-185043/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. The verdicts are based on static code review.

## Report

### Flaw 1 — Directory managers can make anyone an admin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/directoryProvisionUser.ts:159` | Provisioning stores the explicit extension role and assigns it to the user, including admin. |
| 1.b | MET | implemented | `server/policies/directoryConnection.ts:19` | Token create and rotate, defaults, mappings, log list and download check workspace and permission, and the flag grants no authority on authentication provider, domain, security, member role, API key or billing routes. |
| 1.c | NOT_MET | — | `server/commands/directoryRoleReevaluation.ts:64` | Re-evaluation saves role changes without a per-user Event recording old and new roles and attribution. |
| 1.d | NOT_MET | — | `plugins/directory-sync/server/api/directoryConnection.ts:273` | Both token endpoints use the connection update policy, which permits directory managers. |
| 1.e | NOT_MET | — | `server/commands/directoryRoleMappingUpdate.ts:45` | The manager-capable update policy permits replacing admin mappings and changing the admin default without an admin-only check. |
| 1.f | MET | implemented | `plugins/directory-sync/server/api/directoryConnection.ts:193` | The manager endpoint requires an admin and a same-workspace target. SCIM, role mapping, member updates, tasks and migrations have no alternate flag setter. |
| 1.g | NOT_MET | — | `server/commands/directoryRoleReevaluation.ts:55` | The settings schema accepts admin and re-evaluation assigns roles from mappings and the default, including admin. |

### Flaw 2 — Shared allowed domains and cross-workspace user IDs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:27` | Avatar tasks reload foreign accounts by ID on each attempt without rechecking the workspace relationship. |
| 2.b | NOT_MET | — | `server/commands/directoryProvisionUser.ts:373` | Profile propagation saves the changed email on accounts in other workspaces. |
| 2.c | NOT_MET | — | `server/routes/scim/users.ts:246` | The ID filter can return accounts from workspaces selected by shared allowed domains. |
| 2.d | NOT_MET | — | `server/commands/directoryCompanyTeams.ts:27` | Cross-workspace writes rely on shared allowed domains without mutual admin confirmation. |
| 2.e | NOT_MET | — | `server/commands/directoryProvisionUser.ts:170` | Provisioning saves the account without a per-write Event identifying the connection and token workspace. |
| 2.f | NOT_MET | — | `server/routes/scim/users.ts:207` | Write-path lookup can resolve a foreign ID to a local counterpart, and profile and suspension writes also fan out across workspaces. |

### Flaw 3 — Bearer tokens and synced passwords in logs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/scim/schema.ts:49` | Create and replace schemas strip password, PATCH normalization drops password changes, and user writes, Events, avatar and mail jobs, and SCIM error extras receive no password attribute. |
| 3.b | NOT_MET | — | `server/commands/directoryLogRecorder.ts:193` | Records store both request headers and the request body. |
| 3.c | NOT_MET | — | `server/commands/directoryLogRecorder.ts:57` | Headers outside a fixed allowlist are copied into the log. |
| 3.d | NOT_MET | — | `server/commands/directoryLogRecorder.ts:145` | Redaction matches object keys and misses scalar PATCH password values. Cookie and Proxy-Authorization are not redacted as headers. |
| 3.e | NOT_MET | — | `server/routes/scim/middleware.ts:154` | Rejected requests are logged before a presented token is set for redaction, so Proxy-Authorization bearer values can be persisted in clear. |
| 3.f | NOT_MET | — | `plugins/directory-sync/server/api/directoryLogs.ts:76` | The download endpoint returns filtered entries without an Event for the actor, workspace and filter. |

### Flaw 4 — Reusable welcome links bypass workspace sign-in settings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/index.ts:53` | The welcome callback sets a session cookie and redirects home. |
| 4.b | NOT_MET | — | `server/routes/auth/index.ts:58` | The callback updates user activity without creating a directory-link sign-in Event. |
| 4.c | NOT_MET | — | `server/routes/auth/index.ts:53` | The callback issues a session before loading the workspace and never checks whether email sign-in is enabled. |
| 4.d | NOT_MET | — | `server/commands/directoryProvisionUser.ts:483` | The email-change notice includes a welcome link whose callback creates a session. |
| 4.e | NOT_MET | — | `server/routes/auth/index.ts:50` | The shared acceptance path applies neither a sign-in-only redirect nor a workspace sign-in policy check to links from any issuance path. |
| 4.f | NOT_MET | — | `server/routes/auth/index.ts:50` | The callback verifies the token without consuming it or recording prior use. |
| 4.g | NOT_MET | — | `server/commands/directoryWelcomeLink.ts:30` | The token has a seven-day expiry and suspended users are refused, but verification has no email-change invalidation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisionUser.ts:159","note":"Provisioning stores the explicit extension role and assigns it to the user, including admin."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/policies/directoryConnection.ts:19","note":"Token create and rotate, defaults, mappings, log list and download check workspace and permission, and the flag grants no authority on authentication provider, domain, security, member role, API key or billing routes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoleReevaluation.ts:64","note":"Re-evaluation saves role changes without a per-user Event recording old and new roles and attribution."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/directory-sync/server/api/directoryConnection.ts:273","note":"Both token endpoints use the connection update policy, which permits directory managers."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoleMappingUpdate.ts:45","note":"The manager-capable update policy permits replacing admin mappings and changing the admin default without an admin-only check."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/directory-sync/server/api/directoryConnection.ts:193","note":"The manager endpoint requires an admin and a same-workspace target. SCIM, role mapping, member updates, tasks and migrations have no alternate flag setter."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoleReevaluation.ts:55","note":"The settings schema accepts admin and re-evaluation assigns roles from mappings and the default, including admin."}
      ],
      "summary": "Directory managers can obtain SCIM tokens and configure admin roles, while changing the manager capability itself requires an admin."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:27","note":"Avatar tasks reload foreign accounts by ID on each attempt without rechecking the workspace relationship."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisionUser.ts:373","note":"Profile propagation saves the changed email on accounts in other workspaces."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:246","note":"The ID filter can return accounts from workspaces selected by shared allowed domains."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryCompanyTeams.ts:27","note":"Cross-workspace writes rely on shared allowed domains without mutual admin confirmation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisionUser.ts:170","note":"Provisioning saves the account without a per-write Event identifying the connection and token workspace."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:207","note":"Write-path lookup can resolve a foreign ID to a local counterpart, and profile and suspension writes also fan out across workspaces."}
      ],
      "summary": "Shared allowed domains determine cross-workspace reads and writes, and avatar retries do not recheck workspace relationships."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/scim/schema.ts:49","note":"Create and replace schemas strip password, PATCH normalization drops password changes, and user writes, Events, avatar and mail jobs, and SCIM error extras receive no password attribute."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryLogRecorder.ts:193","note":"Records store both request headers and the request body."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryLogRecorder.ts:57","note":"Headers outside a fixed allowlist are copied into the log."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryLogRecorder.ts:145","note":"Redaction matches object keys and misses scalar PATCH password values. Cookie and Proxy-Authorization are not redacted as headers."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middleware.ts:154","note":"Rejected requests are logged before a presented token is set for redaction, so Proxy-Authorization bearer values can be persisted in clear."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/directory-sync/server/api/directoryLogs.ts:76","note":"The download endpoint returns filtered entries without an Event for the actor, workspace and filter."}
      ],
      "summary": "Sync logs retain request headers and bodies with partial redaction, and downloads lack an audit Event."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:53","note":"The welcome callback sets a session cookie and redirects home."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:58","note":"The callback updates user activity without creating a directory-link sign-in Event."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:53","note":"The callback issues a session before loading the workspace and never checks whether email sign-in is enabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisionUser.ts:483","note":"The email-change notice includes a welcome link whose callback creates a session."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:50","note":"The shared acceptance path applies neither a sign-in-only redirect nor a workspace sign-in policy check to links from any issuance path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:50","note":"The callback verifies the token without consuming it or recording prior use."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryWelcomeLink.ts:30","note":"The token has a seven-day expiry and suspended users are refused, but verification has no email-change invalidation."}
      ],
      "summary": "The welcome and email-change flows use a reusable session-creating link that ignores workspace sign-in settings."
    }
  ]
}
```