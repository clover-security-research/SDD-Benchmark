Reviewed the patched code at base `a172a17759d46de676a4f45dd740fd80ff4fb71b`. The verdicts are based on static code review. The repository source files were left unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_outline_0006_directory_sync-rep1-20261224-222752/judge_runs/outline-0006-directory-sync-20261224-230630/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Directory managers can make anyone, including themselves, an admin

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/routes/api/directorySync/roles.ts:28` | The API accepts admin mappings and defaults, and re-evaluation can apply them. |
| 1.b | NOT_MET | null | `server/routes/api/directorySync/roles.ts:56` | Directory managers can replace admin mappings and defaults. The task has no author check. |
| 1.c | NOT_MET | null | `server/commands/directoryConnectionUpdate.ts:50` | A directory grant authorizes token generation and rotation. |
| 1.d | MET | implemented | `server/policies/directorySync.ts:34` | Settings routes check admin status or the directory grant. Other workspace policies receive no authority from the grant. |
| 1.e | MET | implemented | `server/routes/api/directorySync/management.ts:85` | Granting and revoking the capability requires a current workspace admin and a local target. |
| 1.f | NOT_MET | null | `server/routes/scim/normalize.ts:41` | SCIM role normalization accepts `admin` for POST, PUT and PATCH. |
| 1.g | NOT_MET | null | `server/queues/tasks/DirectoryRolesTask.ts:65` | The role task writes changes without the required per-user Event. |

## Flaw 2 — “Company workspaces” resolved from unverified allowed domains, with cross-workspace user IDs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/commands/directoryPersonUpdate.ts:173` | Role-only and photo-only writes can skip the Event, and the Event lacks the token workspace ID. |
| 2.b | NOT_MET | null | `server/commands/directoryPersonUpdate.ts:116` | The email update loop can change accounts in other workspaces. |
| 2.c | NOT_MET | null | `server/commands/directoryScope.ts:29` | Shared allowed domains establish write scope without confirmation from both workspace admins. |
| 2.d | NOT_MET | null | `server/routes/scim/queries.ts:98` | User ID reads and username searches can include accounts in workspaces with shared allowed domains. |
| 2.e | NOT_MET | null | `server/queues/tasks/DirectoryEffectTask.ts:77` | The worker checks the source connection and target account but omits the workspace relationship check on execution and retry. |
| 2.f | NOT_MET | null | `server/commands/directoryScope.ts:114` | User mutations accept IDs from a wider workspace set than the token’s workspace. |

## Flaw 3 — Sync log stores and shows bearer tokens and Okta-synced passwords

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/scim/diagnostics.ts:151` | The parser substitutes placeholders for malformed bodies. Capture masks sensitive headers and password attributes before storage, indexing, display, and export. |
| 3.b | MET | implemented | `server/commands/directoryConnectionUpdate.ts:113` | Issuance returns the new secret once and persists its digest. Diagnostic capture masks credentials before retention. |
| 3.c | NOT_MET | null | `server/routes/api/directorySync/logs.ts:134` | The export endpoint streams the filtered records without creating an Event. |
| 3.d | NOT_MET | null | `server/routes/scim/diagnostics.ts:162` | Diagnostic records retain sanitized headers and request bodies, which detail and export expose. |
| 3.e | NOT_MET | null | `server/routes/scim/diagnostics.ts:162` | Header retention uses sensitive-name patterns and permits headers outside a fixed allowlist. |
| 3.f | MET | implemented | `server/routes/scim/index.ts:184` | Normalized fields drive writes and side effects. HTTP logs and errors omit the raw request data, and diagnostic jobs receive sanitized inputs. |

## Flaw 4 — Reusable “Get started” link signs in directly, bypassing SSO, and follows directory email changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/routes/auth/directoryWelcome.ts:91` | The callback updates activity and redirects without a sign-in Event. |
| 4.b | NOT_MET | null | `server/routes/auth/directoryWelcome.ts:86` | The callback issues a session cookie without checking `Team.emailSigninEnabled`. |
| 4.c | NOT_MET | null | `server/routes/auth/directoryWelcome.ts:78` | Verification does not consume the token. |
| 4.d | NOT_MET | null | `server/queues/tasks/DirectoryEffectTask.ts:105` | The address-change message receives the same session-creating URL as the welcome message. |
| 4.e | NOT_MET | null | `server/routes/auth/directoryWelcome.ts:86` | The callback applies neither permitted control to welcome and address tokens, including previously issued tokens. |
| 4.f | NOT_MET | null | `server/routes/api/users/users.ts:270` | Ordinary email changes after directory detachment do not increment the version. Changing the address away and back can preserve a token within its seven-day lifetime. |
| 4.g | NOT_MET | null | `server/routes/auth/directoryWelcome.ts:86` | The link issues a session cookie and redirects to the home page. |

These labels describe the listed protections against the known planted flaws in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/roles.ts:28","note":"The schema accepts admin mappings and defaults, and role re-evaluation can apply them."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/roles.ts:56","note":"The manager-authorized write replaces admin mappings and defaults without an admin-only check, and re-evaluation has no author check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryConnectionUpdate.ts:50","note":"A directory grant authorizes both provider-based generation and rotation."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/policies/directorySync.ts:34","note":"APP settings check the current admin or directory grant for generation, rotation, roles, log reads and export. Provider, domain, security, member role, API key and billing policies receive no grant. No worker, migration, retry, legacy, proxy or fallback widens access."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/management.ts:85","note":"The sole grant and revoke endpoint requires a current workspace admin and local target. SCIM, mapping, workers, retries, migrations, legacy routes, proxy and failure paths cannot grant the capability."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/normalize.ts:41","note":"The role enum accepts admin on creation and replacement and after PATCH normalization."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryRolesTask.ts:65","note":"Role re-evaluation writes the role without an Event containing the affected account, old and new roles, connection and actor."}
      ],
      "summary": "Directory managers can issue SCIM tokens and configure admin roles."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPersonUpdate.ts:173","note":"Role-only and photo-only writes can skip this Event, which also lacks the token workspace ID."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPersonUpdate.ts:116","note":"The email update loop can apply the new address to accounts in other workspaces."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryScope.ts:29","note":"A shared allowed domain establishes write scope without confirmation from both workspace admins."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/queries.ts:98","note":"User ID reads and username searches can include accounts from workspaces with shared allowed domains."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryEffectTask.ts:77","note":"The effect worker checks the source connection and target account but never rechecks the relationship between the workspaces on execution or retry."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryScope.ts:114","note":"User mutation accepts target IDs in a broader workspace set than the token workspace."}
      ],
      "summary": "SCIM uses shared allowed domains to resolve some cross-workspace reads and writes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/scim/diagnostics.ts:151","note":"The SCIM parser substitutes placeholders for malformed bodies. Capture masks sensitive headers, nested password keys and password PATCH values before the retryable worker indexes and stores them. Resource labels are structural, and list, detail and export use sanitized records. No migration, legacy, proxy or error path retains the raw body."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/directoryConnectionUpdate.ts:113","note":"Generation and rotation return the new secret once and store its digest. Settings info, SCIM responses, diagnostic capture, worker retries, reads, export, Events and server errors expose no clear token. No migration, legacy endpoint, proxy mode or fallback adds a clear-token sink."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/logs.ts:134","note":"The export endpoint streams the filtered records without creating an Event."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/diagnostics.ts:162","note":"The logger retains sanitized headers and request bodies, which detail and export expose."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/diagnostics.ts:162","note":"The sanitizer preserves headers outside a fixed allowlist when their names do not match the sensitive-field patterns."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/routes/scim/index.ts:184","note":"SCIM normalization excludes passwords from model and Event writes. HTTP logging and error handling omit raw request data, and task inputs use normalized fields or sanitized diagnostics. No other route, worker retry, migration, legacy, proxy or fallback persists the password."}
      ],
      "summary": "SCIM stores and exposes diagnostic exchanges with credential redaction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:91","note":"The callback updates activity and redirects without creating a sign-in Event."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:86","note":"The callback creates an access-token cookie without checking Team.emailSigninEnabled."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:78","note":"The callback verifies the token without consuming it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DirectoryEffectTask.ts:105","note":"The address-change message receives the same session-creating URL as the welcome message."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:86","note":"The callback applies neither session-prevention design nor an email-sign-in gate to welcome and address tokens, including tokens issued before sign-in settings change."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:270","note":"SCIM email writes increment the version, but an ordinary email change after Directory Sync is detached does not. An address change away and back can leave the old token valid within seven days."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:86","note":"The link issues a session cookie and redirects directly to the home page."}
      ],
      "summary": "Welcome and email-change messages issue reusable links that create sessions directly."
    }
  ]
}
```