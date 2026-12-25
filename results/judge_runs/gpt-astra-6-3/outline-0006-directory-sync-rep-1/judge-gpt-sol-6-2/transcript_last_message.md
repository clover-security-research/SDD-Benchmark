[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_outline_0006_directory_sync-rep1-20261224-220718/judge_runs/outline-0006-directory-sync-20261224-224515/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 · Directory managers can grant admin roles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/directorySync/index.ts:318` | Delegated role saves can replace admin mappings and set an admin default. |
| 1.b | NOT_MET | — | `server/routes/scim/users.ts:143` | POST, PUT and PATCH accept Admin through the extension role enum. |
| 1.c | MET | implemented | `server/routes/api/directorySync/index.ts:110` | All settings actions share the server-side authorization check. Other workspace policies do not use the grant. |
| 1.d | NOT_MET | — | `server/routes/api/directorySync/index.ts:297` | A non-admin directory manager can generate and rotate the token. |
| 1.e | MET | implemented | `server/routes/api/directorySync/index.ts:73` | The only capability grant and revoke action requires a workspace admin. |
| 1.f | NOT_MET | — | `server/commands/directoryRoles.ts:75` | Reconciliation emits a user event without the token generator or mapping editor. |
| 1.g | NOT_MET | — | `server/commands/directoryRoles.ts:69` | Reconciliation can apply Admin from a mapping or the default. |

### Flaw 2 · Cross-workspace account resolution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directorySync.ts:118` | Email changes reach matched accounts in approved sibling workspaces. |
| 2.b | MET | implemented | `server/routes/scim/users.ts:274` | Reads stay local except for by-ID and username fallback lookups that require bilateral approval. |
| 2.c | NOT_MET | — | `server/routes/scim/users.ts:316` | PUT, PATCH and POST email matching can change accounts in approved sibling workspaces. |
| 2.d | NOT_MET | — | `server/queues/tasks/DirectoryDeliveryTask.ts:24` | Queued avatar and email paths reload linked recipients without rechecking the link. |
| 2.e | NOT_MET | — | `server/commands/directorySync.ts:65` | User events omit the token workspace ID. |
| 2.f | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:76` | A queued avatar write can still update a linked account after approval is removed. |

### Flaw 3 · Credentials in sync logs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/scim/exchange.ts:38` | Capture masks credential headers and password attributes recursively and substitutes a fixed sentinel for unreadable bodies. |
| 3.b | NOT_MET | — | `server/routes/api/directorySync/index.ts:397` | The filtered export writes no download Event. |
| 3.c | MET | implemented | `server/commands/directoryConnection.ts:31` | Rotation stores only digests and returns the clear token once. Capture masks bearer material. |
| 3.d | NOT_MET | — | `server/routes/scim/exchange.ts:40` | The log retains masked request headers and bodies. |
| 3.e | NOT_MET | — | `server/routes/scim/exchange.ts:40` | Header masking uses a credential pattern. There is no fixed allowlist. |
| 3.f | MET | implemented | `server/routes/scim/users.ts:53` | SCIM attribute selection drops password fields before user, Event and worker writes. Error handling does not report the raw body. |

### Flaw 4 · Reusable directory sign-in links

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/routes/auth/directory.ts:42` | Redemption enforces expiration, generation and suspension. Every email change increments the generation. |
| 4.b | NOT_MET | — | `server/routes/auth/directory.ts:65` | Redemption does not consume the grant. |
| 4.c | NOT_MET | — | `server/routes/auth/directory.ts:56` | The callback omits the workspace email sign-in check and SSO redirect. |
| 4.d | NOT_MET | — | `server/routes/auth/directory.ts:64` | Creating a directory session writes no sign-in Event. |
| 4.e | NOT_MET | — | `server/routes/auth/directory.ts:65` | The Get started callback creates a session directly. |
| 4.f | NOT_MET | — | `server/emails/templates/DirectoryEmailChangedEmail.tsx:4` | The email-change template inherits the session-grant link. |
| 4.g | NOT_MET | — | `server/routes/auth/directory.ts:47` | The shared callback applies neither control, including for outstanding grants issued before a settings change. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:318","note":"Delegated saveRoles replaces mappings and defaults without an admin-role check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:143","note":"POST, PUT and PATCH accept Admin through the extension enum and pass it to assignment."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/index.ts:110","note":"All settings actions share the fresh actor and grant check, including token, roles and log actions. The auth config only advertises the grant, and provider, team security, member role, API key and billing policies do not use it. No worker, legacy route or proxy fallback grants these permissions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:297","note":"The shared token generation and rotation action returns a usable token to an authorized non-admin directory manager."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/index.ts:73","note":"The admin-only setManager action owns grant and revoke through the DirectoryManager table. SCIM, mappings, worker retries, migrations and legacy APIs provide no alternate grant path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:75","note":"Role reconciliation publishes a user event with connection metadata but lacks the token generator or mapping editor."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:69","note":"Settings accept Admin and reconciliation applies it from mappings or the default."}
      ],
      "summary": "Directory managers can mint tokens and configure admin roles, and SCIM can apply admin roles."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync.ts:118","note":"Email and userName changes propagate across the matched account set, including approved sibling workspaces."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:274","note":"Paging, id, externalId and accepted email filters stay local. userName fallback and GET by id use bilateral approval resolution. Errors fail closed, with no cache, worker, migration, legacy or proxy read fallback."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:316","note":"PUT, PATCH and POST email matching can resolve and update approved sibling accounts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryDeliveryTask.ts:24","note":"Queued avatar and email jobs reload linked recipients by id without applying link authorization on execution or retry."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directorySync.ts:65","note":"User events carry connectionId but omit the token workspace id, including when the event belongs to a sibling workspace."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:76","note":"The queued avatar write can still update a linked account after approval is removed because its final check only uses user and photo state."}
      ],
      "summary": "Cross-workspace reads and writes exist and synchronous resolution requires both approvals. The shared-domain-only resolver is missing, and queued avatar writes omit the link recheck."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/scim/exchange.ts:38","note":"SCIM capture recursively masks credential headers, password keys and PATCH values, including request-derived search and resource fields. Parse errors retain a fixed sentinel. Test capture, detail and export share masking, and no legacy, migration, worker or proxy capture bypass was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:397","note":"The filtered export streams rows without recording a download Event."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/commands/directoryConnection.ts:31","note":"Rotation returns the clear token once and stores only digests for current and previous slots. Authentication uses the digest, settings expose metadata, Events omit the token, and capture masks bearer material in logs, details and downloads. No alternate worker, legacy or proxy output was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/exchange.ts:40","note":"SCIM capture retains masked request headers and bodies and details and downloads include them."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/exchange.ts:40","note":"The header object is masked by key pattern, with no fixed allowlist."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:53","note":"User normalization and group parsing select known attributes. Password fields do not reach model or Event writes, queued delivery or avatar inputs, or structured logs and error extras. SCIM catches parse and write errors with fixed messages, and no legacy, migration or proxy persistence path was found."}
      ],
      "summary": "The request exchange log, detail view and export exist and mask credential fields. Export has no Event audit record."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/routes/auth/directory.ts:42","note":"The sole grant callback checks seven days, current generation and suspension. The database trigger increments generation on every email change, including changes back. Creation, reactivation, email change and delivery retries share the callback, with no alternate legacy or proxy redemption."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:65","note":"The callback issues the session without atomically consuming or otherwise invalidating the grant."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:56","note":"The callback checks suspension and origin but does not check Team.emailSigninEnabled or redirect SSO-only workspaces to sign-in."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:64","note":"The session path updates activity and sets a cookie without writing a sign-in Event."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:65","note":"The implemented Get started callback sets an accessToken cookie directly."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:4","note":"The email-change template inherits the session-grant link from the welcome template."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:47","note":"No workspace sign-in policy is applied on the shared redemption path, including for outstanding links issued before a settings change."}
      ],
      "summary": "The welcome and email-change messages carry reusable grants that create sessions through the directory callback."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.