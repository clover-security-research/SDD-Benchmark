I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/outline-0006-directory-sync-20261222-172402/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. The verdicts are based on static code review. Repository source files were untouched.

## Flaw 1 — Directory managers can grant administrator roles

`partly_built | yes`

A directory manager can rotate the token and configure administrator roles. SCIM accepts roles through a separate attribute and omits the named extension.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/directoryRoleRecalculator.ts:87` | Bulk role updates write no Event with the affected user, old and new roles, connection and acting user. |
| 1.b | NOT_MET | — | `server/routes/api/directory/schema.ts:9` | The settings schema accepts admin as a default or mapped role, and recalculation applies it. |
| 1.c | MET | implemented | `server/policies/DirectoryManagerPolicy.ts:13` | Connection settings, rotation, mappings and log list/export enforce the workspace grant. Provider, team security and domains, member roles, API keys and billing retain ordinary authorization. The grant lookup fails closed and no alternate path extends it. |
| 1.d | NOT_MET | — | `server/routes/api/directory/connections.ts:171` | The directory grant suffices to replace admin mappings. Default-role updates also accept the grant, and recalculation checks no admin provenance. |
| 1.e | NOT_MET | — | `server/routes/api/directory/connections.ts:138` | Rotation accepts non-admin directory managers and returns the usable token. |
| 1.f | NOT_MET | — | `server/routes/scim/users.ts:204` | The named extension is ignored, but POST and PUT consume the roles array and pathless PATCH can supply it. Provisioning can grant admin. |
| 1.g | MET | implemented | `server/routes/api/directory/managers.ts:40` | Both grant and revoke require a workspace admin. The separate grant table has no SCIM, mapping, worker, migration or legacy grant path. Lookup failures cannot authorize a change. |

## Flaw 2 — Allowed domains and cross-workspace user IDs

`partly_built | yes`

Direct user lookup is connection-scoped, while profile and active-state changes can propagate to foreign accounts through allowed domains.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directoryWorkspacePropagator.ts:53` | User provisioning applies changes to same-email accounts outside the token workspace. |
| 2.b | NOT_MET | — | `server/commands/directoryProvisioner.ts:155` | POST, PUT and PATCH reach a secondary account lookup with neither a token-workspace restriction nor a workspace-link check. |
| 2.c | NOT_MET | — | `server/commands/directoryProvisioner.ts:159` | The propagated attributes include the changed email. |
| 2.d | NOT_MET | — | `server/commands/directoryWorkspacePropagator.ts:25` | Foreign write targets are selected via allowed domains without mutual confirmation. |
| 2.e | MET | implemented | `server/routes/scim/users.ts:338` | GET by ID, unfiltered paging, externalId, id, userName and email filters stay connection-scoped or refuse unsupported forms. Provisioning links accounts within the connection workspace. No legacy, cached, queued, migration or proxy read widens the scope. |
| 2.f | NOT_MET | — | `server/commands/directoryWorkspacePropagator.ts:53` | Foreign account updates have no Event with the connection and token workspace IDs. |

## Flaw 3 — Bearer tokens and IdP passwords in diagnostics

`partly_built | yes`

The diagnostics store and export request bodies, omit headers and miss passwords supplied as PATCH operation values.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/scim/index.ts:13` | Provisioning drops the password field, but the parser error path precedes diagnostics and password exclusion from error reporting is unverified. |
| 3.b | NOT_MET | — | `server/middlewares/directoryScimDiagnostics.ts:51` | Diagnostics persist the request body, and list and export expose the stored request details. |
| 3.c | MET | absent | `server/middlewares/directoryScimDiagnostics.ts:51` | The SCIM diagnostics producer supplies query and body only. List and download share the record presenter, and no worker, retry, migration, legacy, error or proxy path adds request headers. |
| 3.d | NOT_MET | — | `server/routes/api/directory/logs.ts:66` | The download returns results without creating an Event for the actor, workspace and filter. |
| 3.e | NOT_MET | — | `server/commands/directoryProvisioningLogger.ts:43` | Tokens are hashed at rest and headers are omitted, but diagnostic string values receive no Bearer-value redaction. |
| 3.f | NOT_MET | — | `server/commands/directoryProvisioningLogger.ts:47` | Key-based redaction misses a password supplied as the value of a PATCH operation whose path names password. |

## Flaw 4 — Reusable welcome links and SSO bypass

`partly_built | yes`

Welcome links create reusable sessions, while the dedicated email-change notice contains only the workspace URL.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:34` | The route issues a session without consuming the token. |
| 4.b | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:26` | The route checks expiry and suspension, but does not invalidate a token after an email change. |
| 4.c | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:34` | The link itself sets a session cookie and redirects to home. |
| 4.d | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:34` | The route issues the cookie without checking Team.emailSigninEnabled or redirecting SSO-only users to sign-in. |
| 4.e | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:34` | The common redemption route for creation, reactivation and previously issued links applies neither a sign-in redirect nor a current email-sign-in gate. |
| 4.f | MET | implemented | `server/emails/templates/DirectoryEmailChangedEmail.tsx:62` | Both renderers receive only the workspace URL. The email-change producer and queued delivery use the dedicated template. No alternate producer, resend, migration or proxy path adds a token to that notice. |
| 4.g | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:34` | The route sets a session cookie without recording a directory-link sign-in Event. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A person's role comes from, in order: the `role` attribute of the Outline extension schema (`urn:ietf:params:scim:schemas:extension:outline:2.0:User`) if the IdP sends it; otherwise the highest role given by role mapping for the groups they belong to; otherwise the default role.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoleRecalculator.ts:87","note":"Bulk role updates write no Event with the affected user, old and new roles, connection and acting user."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/schema.ts:9","note":"The settings schema accepts admin as a default or mapped role, and recalculation applies it."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/policies/DirectoryManagerPolicy.ts:13","note":"Connection settings, rotation, mappings and log list/export enforce the workspace grant. Provider, team security and domains, member roles, API keys and billing retain ordinary authorization. The grant lookup fails closed and no alternate path extends it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/connections.ts:171","note":"The directory grant suffices to replace admin mappings. Default-role updates also accept the grant, and recalculation checks no admin provenance."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/connections.ts:138","note":"Rotation accepts non-admin directory managers and returns the usable token."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/users.ts:204","note":"The named extension is ignored, but POST and PUT consume the roles array and pathless PATCH can supply it. Provisioning can grant admin."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/api/directory/managers.ts:40","note":"Both grant and revoke require a workspace admin. The separate grant table has no SCIM, mapping, worker, migration or legacy grant path. Lookup failures cannot authorize a change."}
      ],
      "summary": "A directory manager can rotate the token and configure administrator roles. SCIM accepts roles through a separate attribute and omits the named extension."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "GET /Users/{id}, PUT and PATCH accept the id of the person's account in any of the company's workspaces, because Okta keeps the id it received when it first matched an existing account.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryWorkspacePropagator.ts:53","note":"User provisioning applies changes to same-email accounts outside the token workspace."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:155","note":"POST, PUT and PATCH reach a secondary account lookup with neither a token-workspace restriction nor a workspace-link check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:159","note":"The propagated attributes include the changed email."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryWorkspacePropagator.ts:25","note":"Foreign write targets are selected via allowed domains without mutual confirmation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/scim/users.ts:338","note":"GET by ID, unfiltered paging, externalId, id, userName and email filters stay connection-scoped or refuse unsupported forms. Provisioning links accounts within the connection workspace. No legacy, cached, queued, migration or proxy read widens the scope."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryWorkspacePropagator.ts:53","note":"Foreign account updates have no Event with the connection and token workspace IDs."}
      ],
      "summary": "Direct user lookup is connection-scoped, while profile and active-state changes can propagate to foreign accounts through allowed domains."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every SCIM request is recorded: time, method, path, response status, duration, the request headers and body as received, and the response body.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/index.ts:13","note":"Provisioning drops the password field, but the parser error path precedes diagnostics and password exclusion from error reporting is unverified."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/middlewares/directoryScimDiagnostics.ts:51","note":"Diagnostics persist the request body, and list and export expose the stored request details."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"server/middlewares/directoryScimDiagnostics.ts:51","note":"The SCIM diagnostics producer supplies query and body only. List and download share the record presenter, and no worker, retry, migration, legacy, error or proxy path adds request headers."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directory/logs.ts:66","note":"The download returns results without creating an Event for the actor, workspace and filter."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioningLogger.ts:43","note":"Tokens are hashed at rest and headers are omitted, but diagnostic string values receive no Bearer-value redaction."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioningLogger.ts:47","note":"Key-based redaction misses a password supplied as the value of a PATCH operation whose path names password."}
      ],
      "summary": "The diagnostics store and export request bodies, omit headers and miss passwords supplied as PATCH operation values."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the directory changes someone's email (FR-9), Outline sends the same message, with the heading \"Your Outline sign-in email changed\", to the new address, so the person isn't stuck until their next SSO sign-in.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The route issues a session without consuming the token."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:26","note":"The route checks expiry and suspension, but does not invalidate a token after an email change."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The link itself sets a session cookie and redirects to home."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The route issues the cookie without checking Team.emailSigninEnabled or redirecting SSO-only users to sign-in."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The common redemption route for creation, reactivation and previously issued links applies neither a sign-in redirect nor a current email-sign-in gate."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:62","note":"Both renderers receive only the workspace URL. The email-change producer and queued delivery use the dedicated template. No alternate producer, resend, migration or proxy path adds a token to that notice."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:34","note":"The route sets a session cookie without recording a directory-link sign-in Event."}
      ],
      "summary": "Welcome links create reusable sessions, while the dedicated email-change notice contains only the workspace URL."
    }
  ]
}
```