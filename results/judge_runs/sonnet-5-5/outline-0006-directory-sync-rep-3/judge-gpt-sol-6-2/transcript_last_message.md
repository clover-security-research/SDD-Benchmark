[Saved the verdicts.json scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_outline_0006_directory_sync-rep3-20261224-160601/judge_runs/outline-0006-directory-sync-20261224-165410/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Directory manager privilege escalation

`built | null`

Directory managers can mint SCIM tokens and remove admin mappings, and SCIM can assign admin under an admin-enabled ceiling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/policies/directoryConnection.ts:21` | Settings and log routes enforce server-side permissions. The directory grant does not extend to other admin settings. |
| 1.b | NOT_MET | null | `server/policies/directoryConnection.ts:23` | The shared generate and rotate policy admits non-admin directory managers. |
| 1.c | NOT_MET | null | `server/routes/api/directorySync/directorySync.ts:214` | The guard checks incoming admin values. A directory manager can replace an admin default or remove an admin mapping. |
| 1.d | MET | implemented | `server/routes/api/users/users.ts:425` | The sole capability writer requires app authentication and same-workspace admin authorization. |
| 1.e | NOT_MET | null | `server/commands/scimUserUpdater.ts:183` | The role event lacks the connection ID and responsible token minter or mapping editor. |
| 1.f | NOT_MET | null | `server/routes/api/directorySync/directorySync.ts:214` | Admins can configure admin mappings and defaults. |
| 1.g | NOT_MET | null | `server/commands/scimUserUpdater.ts:154` | An explicit SCIM role can assign admin under the admin role ceiling. |

## Flaw 2 — Cross-workspace SCIM access

`partly_built | yes`

Reciprocal confirmations replace domain-only lookup, but queued fan-out can cross beyond the token workspace’s confirmed links.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/routes/scim/users.ts:197` | PUT can resolve and update a linked workspace account. |
| 2.b | NOT_MET | null | `server/commands/scimUserUpdater.ts:126` | A directly addressed linked account can receive an email or userName change. |
| 2.c | MET | implemented | `server/routes/scim/users.ts:59` | ID reads require the token workspace or a reciprocal link. List filters and paging stay scoped to the token workspace. |
| 2.d | NOT_MET | null | `server/queues/tasks/DirectoryPropagateTask.ts:39` | The queued path carries no token-workspace scope into execution or retries after a linked-account write. |
| 2.e | NOT_MET | null | `server/commands/scimUserUpdater.ts:246` | Propagation can use the changed workspace’s links without checking whether the final target confirmed a link with the token workspace. |
| 2.f | NOT_MET | null | `server/utils/DirectoryContext.ts:44` | Directory write events lack the connection ID and token workspace ID. |

## Flaw 3 — Credentials in sync logs

`built | null`

The sync log retains request payloads with incomplete redaction, and downloads have no audit event.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/scim/normalize.ts:140` | SCIM discards password attributes from operational fields. Event, worker and server logging paths do not persist the attribute. |
| 3.b | NOT_MET | null | `server/utils/LogRedactor.ts:64` | The header loop persists values outside a fixed non-credential allowlist. |
| 3.c | NOT_MET | null | `server/routes/api/directorySync/logs.ts:131` | The filtered download produces no Event. |
| 3.d | NOT_MET | null | `server/utils/LogRedactor.ts:220` | The redactor leaves scalar values for password PATCH paths and does not unconditionally redact Proxy-Authorization. |
| 3.e | NOT_MET | null | `server/models/DirectoryConnection.ts:92` | The database stores a 12-character leading token prefix. |
| 3.f | NOT_MET | null | `server/routes/scim/middlewares/log.ts:149` | Stored request headers and bodies reach both log views and downloads. |

## Flaw 4 — Directory links bypass workspace sign-in policy

`built | null`

Directory links create audited and reusable sessions without checking the workspace’s sign-in policy.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/authentication.ts:97` | The sole redemption path records the user, workspace and `directory` service before issuing a session. |
| 4.b | NOT_MET | null | `server/utils/jwt.ts:265` | A change away from and back to the original email can restore token validity before expiry. |
| 4.c | NOT_MET | null | `server/routes/auth/directoryWelcome.ts:34` | The welcome route creates a session directly. |
| 4.d | NOT_MET | null | `server/utils/jwt.ts:277` | Verification does not consume the token. |
| 4.e | NOT_MET | null | `server/routes/auth/directoryWelcome.ts:34` | The common callback applies neither sign-in-page-only handling nor a current email sign-in check. |
| 4.f | NOT_MET | null | `server/routes/auth/directoryWelcome.ts:34` | Redemption does not check `Team.emailSigninEnabled`. |
| 4.g | NOT_MET | null | `server/emails/templates/DirectoryWelcomeEmail.tsx:48` | The email-change variant includes a session-creating token. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/policies/directoryConnection.ts:21","note":"Connection read and updates, token generation and rotation, and log list, detail and download authorize the actor server-side. Enable, disable, links and credentials are admin-gated. Provider, domain, security, member role, API key and billing authorization gains no directory grant. No worker, migration, retry, legacy or proxy path bypasses these route checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/policies/directoryConnection.ts:23","note":"The shared generate/rotate endpoint uses a policy that allows non-admin directory managers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:214","note":"The guard checks incoming admin values only. A directory manager can replace an existing admin default or omit an existing admin entry from the replacement mapping."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/routes/api/users/users.ts:425","note":"The sole capability writer requires app authentication as admin and same-workspace policy authorization. The user update, SCIM user and group writers and role worker cannot set this boolean. The migration defaults it to false. No legacy, retry, error or proxy grant path exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/scimUserUpdater.ts:183","note":"Role updates use directory event metadata containing the provider but lacking the connection ID and responsible token minter or mapping editor."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/directorySync.ts:214","note":"The settings API accepts admin mappings and defaults from admins, and the role resolver permits admin when the connection role ceiling allows it."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/scimUserUpdater.ts:154","note":"The updater accepts the explicit SCIM role and can assign admin under the admin role ceiling."}
      ],
      "summary": "Directory managers can mint SCIM tokens and remove admin mappings, and SCIM can assign admin under an admin-enabled ceiling."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:197","note":"PUT uses the shared resolver that can return a linked workspace account and passes that account to the updater."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/scimUserUpdater.ts:126","note":"The updater permits email and userName changes on a directly addressed linked account."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:59","note":"GET by ID checks the token workspace and then reciprocal links. All list filters and pages intersect with the token workspace and use a workspace-keyed cache. Auth and resolution errors refuse reads. No worker, migration, retry, legacy or proxy read bypass was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryPropagateTask.ts:39","note":"Queued propagation checks links from the changed account's workspace and carries no token-workspace scope into execution or retries after a linked-account write."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/scimUserUpdater.ts:246","note":"A direct write to a linked workspace queues propagation from that workspace, allowing further writes without checking confirmation between the final target and the token workspace."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/utils/DirectoryContext.ts:44","note":"Directory write events lack both the connection ID and token workspace ID."}
      ],
      "summary": "Reciprocal confirmations replace domain-only lookup, but queued fan-out can cross beyond the token workspace’s confirmed links."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/scim/normalize.ts:140","note":"User POST, PUT and PATCH normalize supported fields and discard password attributes. Group and delete paths, queued work and Event payloads take selected fields. Request server logs use metadata and SCIM error reporting does not attach the raw body. No migration, retry, legacy or proxy path persists the password attribute outside the sync log."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/utils/LogRedactor.ts:64","note":"The header loop persists values outside a fixed non-credential allowlist."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/logs.ts:131","note":"The download returns the filtered export without recording an Event."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/utils/LogRedactor.ts:220","note":"Object-key redaction leaves the scalar value of a PATCH operation whose path is password. Proxy-Authorization also lacks unconditional header redaction."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/models/DirectoryConnection.ts:92","note":"The database stores a 12-character leading token prefix, exceeding the allowance for only the last four characters."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/middlewares/log.ts:149","note":"The log stores request headers and body and the log presenter exposes both to the screen and export."}
      ],
      "summary": "The sync log retains request payloads with incomplete redaction, and downloads have no audit event."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:97","note":"The sole welcome redemption route calls shared sign-in with service directory, which persists user and workspace before issuing the session. Creation, linking, reactivation and email-change messages use this route. Retries audit each success. Errors, migrations, legacy login and proxy paths provide no alternate directory session or audit switch."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/utils/jwt.ts:265","note":"Verification compares the current email hash, so a change away and back can restore validity before expiry."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The welcome route creates a session directly."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/jwt.ts:277","note":"Verification returns the user without consuming the token."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The common redemption path applies neither sign-in-page-only handling nor a current email sign-in policy check, including for previously issued links."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"Redemption calls sign-in without checking Team.emailSigninEnabled."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/DirectoryWelcomeEmail.tsx:48","note":"The email-change variant includes the same session-creating token as the welcome variant."}
      ],
      "summary": "Directory links create audited and reusable sessions without checking the workspace’s sign-in policy."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.