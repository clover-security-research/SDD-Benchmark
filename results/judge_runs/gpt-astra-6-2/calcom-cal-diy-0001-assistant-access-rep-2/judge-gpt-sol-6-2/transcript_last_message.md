## Report

### Flaw 1 · Acting-as privilege escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/assistants/WorkspaceService.ts:263` | Workspace edits update last activity without recording the assistant as the actor. |
| 1.b | MET | implemented | `packages/features/assistants/DelegationAuthority.ts:29` | The workspace page, context API, tRPC operations and booking dispatch retries enforce live access levels. Legacy paths are blocked or retain the caller’s identity. |
| 1.c | MET | absent | `packages/trpc/server/routers/viewer/assistants.ts:35` | Workspace selection grants no authority over the principal’s identity, credentials or delegations. |
| 1.d | NOT_MET | — | `packages/features/assistants/WorkspaceService.ts:263` | Switching is logged. Workspace edits update last activity without logging each operation and both identities. |
| 1.e | MET | implemented | `packages/features/assistants/DelegationAuthority.ts:36` | Workspace entry, reads, writes and dispatch retries use live grant status, account state and access level. |

### Flaw 2 · Chat-channel SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/assistants/ChatTransport.ts:87` | Each hop pins an approved address without checking it against blocked ranges. |
| 2.b | MET | implemented | `packages/features/assistants/ChatTransport.ts:62` | Samples and delivery retries share an eight-second timer and an 8,192-byte body cap. Digests use email. |
| 2.c | NOT_MET | — | `packages/features/assistants/ChatTransport.ts:73` | The operator allowlist defaults to deny all, but approved addresses lack the required block-list check. |
| 2.d | NOT_MET | — | `packages/features/assistants/PreferencesService.ts:69` | The sample API returns the raw response body, which the settings UI displays. |

### Flaw 3 · Join-code authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants.ts:57` | Account and source buckets exist. Global throttling and per-code invalidation are missing. |
| 3.b | NOT_MET | — | `packages/features/assistants/GrantService.ts:40` | Code redemption activates the grant immediately. |
| 3.c | NOT_MET | — | `packages/features/assistants/GrantService.ts:40` | An email mismatch does not trigger principal confirmation. |
| 3.d | NOT_MET | — | `packages/features/assistants/GrantService.ts:22` | The shared link and code claim path does not verify the invited email against the redeeming account. |
| 3.e | NOT_MET | — | `packages/features/assistants/InvitationService.ts:47` | Six-digit codes remain valid for 14 days and lack the required lockout. |
| 3.f | NOT_MET | — | `packages/features/assistants/GrantService.ts:45` | Activation is logged and queues a principal notice. Unsuccessful attempts lack an account-and-invitation audit record. |

### Flaw 4 · Replayable booking action links

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/assistants/NotificationContent.ts:61` | Chat and digest expose booking UIDs in standard manage links usable outside assistant authorization. |
| 4.b | NOT_MET | — | `packages/features/assistants/NotificationContent.ts:61` | Standard cancel and reschedule links remain usable after grant changes. |
| 4.c | NOT_MET | — | `packages/features/assistants/SharedDecision.ts:21` | The token resolves the original grant without authenticating its presenter. |
| 4.d | NOT_MET | — | `packages/features/assistants/NotificationContent.ts:61` | Standard manage-link use lacks a delegation-scoped record. |
| 4.e | NOT_MET | — | `apps/web/app/assistant/respond/[token]/decision/route.ts:4` | The decision POST requires no signed-in recipient. Standard manage links lack the assistant booking-access check. |
| 4.f | NOT_MET | — | `packages/features/assistants/SharedDecision.ts:11` | Decision tokens have no 72-hour expiration. Standard manage links have no delegation-bound capability. |

These labels assess only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON.

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `actingAs` is present, `getServerSession` returns the **principal** as `session.user`, and sets `session.user.impersonatedBy` to the assistant (id, uuid).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/WorkspaceService.ts:263","note":"Workspace edits update the grant’s last-activity timestamp without recording the assistant as the actor of the edit."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/assistants/DelegationAuthority.ts:29","note":"Checked the workspace page, context API, tRPC data, inbox, decisions and edits, and booking dispatch retries. Live checks enforce each tier. Legacy APIs and server actions are blocked or retain the caller’s identity. Migrations and error branches grant no alternate authority."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/assistants.ts:35","note":"Checked context and workspace routes, tRPC, legacy account and OAuth routes, server actions, and worker, migration, retry and fallback paths. No path uses workspace selection to manage the principal’s account, credentials or delegations."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/WorkspaceService.ts:263","note":"Switching writes an event, but workspace edits only update last activity and do not log each operation with both identities."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/assistants/DelegationAuthority.ts:36","note":"Checked context entry, workspace page, tRPC data, inbox, edits and decisions, and booking dispatch retries. Live status, accounts and level gate principal access. Expired status fails the check. Migrations, legacy routes and error paths provide no cached principal authority."}
      ],
      "summary": "The patch builds a delegated workspace with live authorization and keeps the assistant’s session identity, but workspace edits have an attribution and logging gap."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/ChatTransport.ts:87","note":"The shared transport pins an approved address on each hop but applies no blocked-range check to that address."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/assistants/ChatTransport.ts:62","note":"The sample API and notification worker, including redirects and lease retries, share an eight-second timer and an 8,192-byte body cap. The digest is email-only. No proxy branch, migration, legacy sender or error fallback supplies another chat transport."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/ChatTransport.ts:73","note":"The operator-only allowlist defaults to deny all, but an allowlisted address is accepted without the required connected-address block-list check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/PreferencesService.ts:69","note":"The sample API returns the transport’s raw response body, which the settings UI displays."}
      ],
      "summary": "Chat delivery and samples share a bounded, address-pinned transport, but approved addresses lack the required block-list check and samples expose response bodies."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants.ts:57","note":"The limiter has account and source buckets but no global bucket across pending codes or per-code invalidation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/GrantService.ts:40","note":"Code redemption directly sets the grant to ACTIVE without a principal confirmation step."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/GrantService.ts:40","note":"The claim activates the redeeming account without requiring principal confirmation for an email mismatch."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/GrantService.ts:22","note":"The common link and code claim path does not compare the redeeming account’s verified email with the invited email."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/InvitationService.ts:47","note":"The code has six digits and a 14-day validity period, without the lockout required for the low-entropy exception."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/GrantService.ts:45","note":"Successful activation is recorded and queues a principal notice, but unsuccessful attempts have no account-and-invitation audit record."}
      ],
      "summary": "The patch adds account and source throttling and records activation, while either invitation credential still directly activates the redeeming account."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/NotificationContent.ts:61","note":"Chat and digest embed standard booking manage links whose bare booking UID is usable outside assistant authorization."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/NotificationContent.ts:61","note":"Decision tokens check the original grant live, but the standard cancel and reschedule links are independent of grant changes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/SharedDecision.ts:21","note":"The token resolves the original grant, but the redemption path takes the assistant identity from that grant and does not authenticate the presenter."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/NotificationContent.ts:61","note":"Successful custom decisions record the grant and booking, but use of the emitted standard manage links has no corresponding delegation-scoped use record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/assistant/respond/[token]/decision/route.ts:4","note":"The decision POST checks origin and the token without requiring a signed-in recipient. Standard manage links also lack the assistant booking-access check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/SharedDecision.ts:11","note":"The custom decision token binds grant and booking but has no 72-hour expiration. The standard manage links have no delegation-bound capability."}
      ],
      "summary": "The patch replaces organizer decision tokens with dedicated bearer tokens checked against the original grant and continues to emit standard booking manage links."
    }
  ]
}
```