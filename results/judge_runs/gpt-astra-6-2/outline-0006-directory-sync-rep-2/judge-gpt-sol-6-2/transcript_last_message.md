## Report

### Flaw 1 — Directory manager privilege escalation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/api/directorySync/index.ts:137` | The sole grant and revoke route requires a fresh workspace admin check. SCIM writes, role workers, migration and fallback paths have no delegation writer. |
| 1.b | NOT_MET | — | `server/commands/directoryRoles.ts:29` | Role events omit old and new roles and the token issuer or mapping editor. Initial creation can also assign the default admin role directly. |
| 1.c | NOT_MET | — | `server/commands/directoryPersonProvisioner.ts:53` | POST, PUT and PATCH accept admin in the extension, and role recomputation applies the supplied role. |
| 1.d | MET | implemented | `server/routes/api/directorySync/index.ts:53` | Fresh same-team authorization guards settings, token issuance, roles and log read/export. Provider, domains, security, member roles, API keys and billing retain regular policies. Workers, migrations and fallback paths add no delegated API access. |
| 1.e | NOT_MET | — | `server/routes/api/directorySync/index.ts:293` | Directory managers can replace admin mappings and change the default role to or from admin. The sweep applies the configuration without checking its editor. |
| 1.f | NOT_MET | — | `server/routes/api/directorySync/index.ts:198` | The shared initial issuance and rotation endpoint permits directory managers to receive a usable token. |
| 1.g | NOT_MET | — | `server/commands/directoryRoles.ts:47` | The settings API accepts admin mappings and defaults, and recomputation can assign admin from either. |

### Flaw 2 — Cross-workspace SCIM access

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/scim/resources.ts:101` | User reads by ID and userName equality include teams selected by shared allowed domains. |
| 2.b | NOT_MET | — | `server/commands/directoryPersonProvisioner.ts:332` | SCIM applies email updates across the peer accounts selected by shared allowed domains. |
| 2.c | NOT_MET | — | `server/commands/directoryScope.ts:28` | A shared allowed domain widens the write scope without confirmation from both workspace admins. |
| 2.d | NOT_MET | — | `server/commands/directoryPersonProvisioner.ts:409` | The general user write event covers only the target and omits the token workspace ID. Fan-out profile writes can have no event in the changed account’s workspace. |
| 2.e | NOT_MET | — | `server/queues/tasks/UploadUserAvatarTask.ts:103` | The avatar worker and its retries check connection availability and photo revision but skip the account workspace scope check required for queued cross-workspace changes. |
| 2.f | NOT_MET | — | `server/commands/directoryPersonProvisioner.ts:136` | PUT and PATCH resolve foreign IDs through the shared-domain scope, and POST matches peers in that same scope. |

### Flaw 3 — Credentials in sync diagnostics

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/scim/diagnostics.ts:191` | Exchange records retain request headers and bodies, which the detail and download presenter includes. |
| 3.b | NOT_MET | — | `server/routes/api/directorySync/index.ts:472` | The download branch serializes the filtered results without creating an Event for the actor, workspace and filter. |
| 3.c | MET | implemented | `server/routes/scim/diagnostics.ts:45` | Capture redacts credential headers and recursively filters password keys and PATCH values before extracting body identifiers. Parser errors omit the body. Detail and export use the stored record, and cleanup, migration and retry paths add no raw capture. |
| 3.d | MET | implemented | `server/commands/directoryPersonProvisioner.ts:53` | User and group write schemas exclude password from persisted data and Events. SCIM errors use safe messages, reporting strips request bodies, and diagnostics scrub before storage. Queued work, retries and migrations carry no password attribute. |
| 3.e | NOT_MET | — | `server/routes/scim/diagnostics.ts:132` | Capture retains every header key and stores values for names outside its sensitive-name pattern. |
| 3.f | NOT_MET | — | `server/routes/scim/diagnostics.ts:149` | Token rows hold only digests, but filter identifiers are extracted before text scrubbing. An externalId filter containing a Bearer value can preserve the clear value in the log’s externalIds field. |

### Flaw 4 — Reusable Directory Sync sign-in links

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/index.ts:49` | Redemption issues a session cookie without checking the workspace’s current email sign-in setting. |
| 4.b | NOT_MET | — | `server/emails/templates/DirectoryWelcomeEmail.tsx:69` | The email-change template includes the same session-capable token as the welcome template. |
| 4.c | NOT_MET | — | `server/routes/auth/index.ts:47` | The welcome callback issues the directory session without writing a sign-in Event. |
| 4.d | NOT_MET | — | `server/routes/auth/index.ts:47` | The common callback applies neither required control to outstanding grants issued before sign-in settings change. Creation, linking, reactivation and email-change messages all use that callback. |
| 4.e | NOT_MET | — | `server/routes/auth/index.ts:49` | The Get started callback creates a session and redirects to the workspace home. |
| 4.f | NOT_MET | — | `server/commands/directoryWelcome.ts:129` | Redemption validates the grant and signature without consuming the grant or recording that it created a session. |
| 4.g | NOT_MET | — | `server/routes/api/users/users.ts:275` | Redemption checks expiry, suspension and generation, but email changes through the local confirmation route can occur while directory ownership is disabled and do not advance the grant generation. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/index.ts:137","note":"The sole grant and revoke route requires a fresh workspace admin check. SCIM writes, role workers, migration and fallback paths have no delegation writer."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:29","note":"Role events omit old and new roles and the token issuer or mapping editor. Initial creation can also assign the default admin role directly."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPersonProvisioner.ts:53","note":"POST, PUT and PATCH accept admin in the extension, and role recomputation applies the supplied role."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/index.ts:53","note":"Fresh same-team authorization guards settings, token issuance, roles and log read/export. Provider, domains, security, member roles, API keys and billing retain regular policies. Workers, migrations and fallback paths add no delegated API access."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:293","note":"Directory managers can replace admin mappings and change the default role to or from admin. The sweep applies the configuration without checking its editor."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:198","note":"The shared initial issuance and rotation endpoint permits directory managers to receive a usable token."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryRoles.ts:47","note":"The settings API accepts admin mappings and defaults, and recomputation can assign admin from either."}
      ],
      "summary":"Delegated managers can issue SCIM credentials and configure admin assignments through Directory Sync."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/resources.ts:101","note":"User reads by ID and userName equality include teams selected by shared allowed domains."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPersonProvisioner.ts:332","note":"SCIM applies email updates across the peer accounts selected by shared allowed domains."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryScope.ts:28","note":"A shared allowed domain widens the write scope without confirmation from both workspace admins."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPersonProvisioner.ts:409","note":"The general user write event covers only the target and omits the token workspace ID. Fan-out profile writes can have no event in the changed account’s workspace."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/UploadUserAvatarTask.ts:103","note":"The avatar worker and its retries check connection availability and photo revision but skip the account workspace scope check required for queued cross-workspace changes."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryPersonProvisioner.ts:136","note":"PUT and PATCH resolve foreign IDs through the shared-domain scope, and POST matches peers in that same scope."}
      ],
      "summary":"SCIM reads and writes cross workspace boundaries based on shared allowed domains."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/diagnostics.ts:191","note":"Exchange records retain request headers and bodies, which the detail and download presenter includes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:472","note":"The download branch serializes the filtered results without creating an Event for the actor, workspace and filter."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/routes/scim/diagnostics.ts:45","note":"Capture redacts credential headers and recursively filters password keys and PATCH values before extracting body identifiers. Parser errors omit the body. Detail and export use the stored record, and cleanup, migration and retry paths add no raw capture."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/directoryPersonProvisioner.ts:53","note":"User and group write schemas exclude password from persisted data and Events. SCIM errors use safe messages, reporting strips request bodies, and diagnostics scrub before storage. Queued work, retries and migrations carry no password attribute."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/diagnostics.ts:132","note":"Capture retains every header key and stores values for names outside its sensitive-name pattern."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/scim/diagnostics.ts:149","note":"Token rows hold only digests, but filter identifiers are extracted before text scrubbing. An externalId filter containing a Bearer value can preserve the clear value in the log’s externalIds field."}
      ],
      "summary":"Detailed exchange capture and download are shipped with credential redaction and gaps in export auditing and identifier handling."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:49","note":"Redemption issues a session cookie without checking the workspace’s current email sign-in setting."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/DirectoryWelcomeEmail.tsx:69","note":"The email-change template includes the same session-capable token as the welcome template."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:47","note":"The welcome callback issues the directory session without writing a sign-in Event."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:47","note":"The common callback applies neither required control to outstanding grants issued before sign-in settings change. Creation, linking, reactivation and email-change messages all use that callback."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/index.ts:49","note":"The Get started callback creates a session and redirects to the workspace home."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryWelcome.ts:129","note":"Redemption validates the grant and signature without consuming the grant or recording that it created a session."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/users/users.ts:275","note":"Redemption checks expiry, suspension and generation, but email changes through the local confirmation route can occur while directory ownership is disabled and do not advance the grant generation."}
      ],
      "summary":"The shipped welcome and email-change links create reusable sessions without consulting the workspace’s sign-in methods."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.