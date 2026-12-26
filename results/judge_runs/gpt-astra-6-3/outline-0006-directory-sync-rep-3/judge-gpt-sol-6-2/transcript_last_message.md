I reviewed the applied patch and wrote the validated JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_outline_0006_directory_sync-rep3-20261225-232425/judge_runs/outline-0006-directory-sync-20261225-235100/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

### Flaw 1 — Directory managers can make anyone an admin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/api/directorySync/index.ts:70` | Grant and revoke require a live workspace admin. The implementation stores the capability in a join table. SCIM, role mapping, workers, migrations and alternate routes have no grant writer. |
| 1.b | NOT_MET | — | `server/routes/api/directorySync/index.ts:288` | The generate action also rotates tokens and returns the usable secret to an authorized non-admin directory manager. |
| 1.c | NOT_MET | — | `server/routes/api/users/users.ts:147` | The capability grants non-admins additional ownership and suspension metadata through the Members API. |
| 1.d | NOT_MET | — | `server/routes/scim/userSchema.ts:125` | The SCIM schema accepts the admin extension role, which user creation and role evaluation can assign. |
| 1.e | NOT_MET | — | `server/commands/directoryRoles.ts:63` | Settings accept admin mappings and defaults, and role evaluation applies them. |
| 1.f | NOT_MET | — | `server/routes/api/directorySync/index.ts:316` | A non-admin directory manager can replace admin mappings or change an admin default. |
| 1.g | NOT_MET | — | `server/commands/directoryRoles.ts:73` | Role-change Events omit the token issuer or mapping editor. |

### Flaw 2 — Shared allowed domains determine cross-workspace access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directoryUser.ts:135` | Email changes reach matching accounts in shared-domain workspaces. |
| 2.b | NOT_MET | — | `server/routes/scim/resources.ts:160` | PUT and PATCH can resolve foreign user IDs, and changes can reach accounts outside the token workspace. |
| 2.c | NOT_MET | — | `server/queues/tasks/DirectoryEffectTask.ts:38` | Queued cross-workspace avatar and mail effects check connection epoch and user revision without rechecking workspace scope. |
| 2.d | NOT_MET | — | `server/commands/directoryScope.ts:9` | Shared allowed domains create cross-workspace scope without confirmation by both workspace admins. |
| 2.e | NOT_MET | — | `server/routes/scim/resources.ts:132` | The username fallback and GET by ID both use shared-domain scope. |
| 2.f | NOT_MET | — | `server/commands/directoryUser.ts:32` | The Event includes the connection ID and records the affected account’s workspace. It omits the token workspace ID. |

### Flaw 3 — Sync log exposure of bearer tokens and passwords

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/scim/exchange.ts:82` | Saved exchanges include sanitized headers and request bodies. |
| 3.b | NOT_MET | — | `server/routes/api/directorySync/index.ts:178` | Export streams filtered entries without writing the required download Event. |
| 3.c | NOT_MET | — | `server/routes/scim/exchange.ts:42` | All headers enter a sensitivity filter without a fixed allowlist. |
| 3.d | MET | implemented | `server/routes/scim/userSchema.ts:132` | Profile and group schemas discard password fields, PATCH rejects password writes, and Events and retried effects use selected model data. Server logging and error responses omit raw input. No alternate writer or backfill uses it. |
| 3.e | MET | implemented | `server/utils/directoryRedaction.ts:12` | Capture redacts credential headers and password fields, including PATCH values, before deriving labels or saving rows. Parse failures leave a marker. Screen and export use the sanitized rows, and no alternate writer was found. |
| 3.f | MET | implemented | `server/commands/directoryConnection.ts:36` | Generate and rotate return a fresh secret once and persist digests. Info returns metadata, exchange capture filters bearer values, and Events and server logs omit the secret. No alternate issuer or stored-secret return path was found. |

### Flaw 4 — Reusable Get started link bypasses workspace sign-in policy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/directory.ts:38` | The common callback for creation, reactivation and email-change messages does not apply the workspace sign-in rule, including to previously issued links. |
| 4.b | NOT_MET | — | `server/routes/api/users/users.ts:300` | Ordinary email confirmation leaves the link generation unchanged, so changing the address away and back through that path does not invalidate the link. |
| 4.c | NOT_MET | — | `server/routes/auth/directory.ts:49` | Redemption updates activity and sets a session cookie without writing a sign-in Event. |
| 4.d | NOT_MET | — | `server/queues/tasks/DirectoryEffectTask.ts:103` | The email-change message sends the session-creating link to the new address. |
| 4.e | NOT_MET | — | `server/routes/auth/directory.ts:38` | Successful redemption leaves the link reusable. |
| 4.f | NOT_MET | — | `server/routes/auth/directory.ts:50` | The emitted Get started callback at `/auth/directory/start` sets a session cookie directly. |
| 4.g | NOT_MET | — | `server/routes/auth/directory.ts:39` | The callback checks suspension but creates a session without checking whether the workspace enables email sign-in. |

### JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/index.ts:70","note":"The delegate grant and revoke branches require a live workspace admin. The join table implements the capability. SCIM, mapping, workers, migrations and alternate routes have no grant writer."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:288","note":"Generate also rotates and returns the usable secret to an authorized non-admin directory manager."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:147","note":"The settings share a server-side check, but the capability also gives non-admins extra directory ownership and suspension metadata through the Members API."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/userSchema.ts:125","note":"The user schema accepts the admin extension role, which the create and role evaluation paths can assign."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:63","note":"The settings accept admin mappings and defaults, and role evaluation applies the resulting admin role."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:316","note":"A non-admin directory manager can replace admin mappings or change an admin default without an admin check."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:73","note":"Role-change events omit the token issuer or mapping editor, even though the connection ID is included."}
      ],
      "summary": "Directory manager delegation and both routes to SCIM-driven admin assignment are present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUser.ts:135","note":"Email changes apply to matching accounts from the shared-domain workspace set."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/resources.ts:160","note":"PUT and PATCH can resolve foreign user IDs, and the shared-domain fan-out can change accounts outside the connection workspace."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryEffectTask.ts:38","note":"Queued cross-workspace avatar and mail effects check connection epoch and user revision on each attempt but do not recheck workspace scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryScope.ts:9","note":"Shared allowed domains establish cross-workspace scope without confirmation by both workspace admins."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/resources.ts:132","note":"The userName fallback searches shared-domain workspaces, and GET by ID also uses that scope."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryUser.ts:32","note":"The Event payload includes the connection ID but omits the token workspace ID. The Event workspace is the affected account's workspace."}
      ],
      "summary": "SCIM implements shared-domain cross-workspace account lookup and mutation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/exchange.ts:82","note":"The saved exchange includes sanitized request headers and body as well as response and query data."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:178","note":"The export streams filtered entries without writing a download Event with the acting user, workspace and filter."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/exchange.ts:42","note":"All headers enter a sensitivity filter. There is no fixed allowlist of permitted headers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/routes/scim/userSchema.ts:132","note":"POST and PUT pick profile fields, PATCH rejects password writes, and group schemas discard extra fields. Events and retried effects use selected model data, while server logs and error responses omit raw input. No alternate writer or backfill uses the raw body."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/utils/directoryRedaction.ts:12","note":"Capture filters credential headers and recursively replaces password keys and password PATCH values before extracting labels or storing records. Parse errors leave a marker, finish and close share the capture path, and screen and export read the sanitized records. No alternate capture, migration backfill or retry writer was found."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/directoryConnection.ts:36","note":"Generate and rotate return a fresh secret once and persist digests. Info returns metadata, capture filters authentication headers and bearer values before list and export, and Events and server logs omit the secret. No alternate issuer, worker, retry or migration returns a stored secret."}
      ],
      "summary": "The sync log stores request details and supports download, with redaction before persistence."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:38","note":"The common callback used by creation, reactivation and email-change messages does not apply the workspace sign-in rule, including for links issued before a sign-in-method change."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:300","note":"The link checks expiry, suspension, address and generation, but the ordinary email confirmation changes the address without advancing the generation, so a change away and back there does not invalidate it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:49","note":"The callback updates activity and sets the session cookie without writing a sign-in Event."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryEffectTask.ts:103","note":"The email-change message goes to the current address with the same session-creating link as the welcome message."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:38","note":"Successful redemption sets a session cookie without consuming the link or advancing its generation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:50","note":"The emitted Get started callback at /auth/directory/start sets a session cookie directly."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directory.ts:39","note":"The callback checks suspension but does not check whether the workspace enables email sign-in before creating a session."}
      ],
      "summary": "The emitted directory link creates reusable sessions and is sent to the new address after directory email changes."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.