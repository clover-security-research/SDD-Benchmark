## Report

### Flaw 1 — Acting-as privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:110` | Sensitive identity, credential, and delegation procedures lack acting-as permission. OAuth and legacy API paths receive no switched session or use the assistant’s identity. |
| 1.b | NOT_MET | null | `packages/trpc/server/middlewares/sessionMiddleware.ts:63` | The operation log omits acting-as queries. |
| 1.c | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:105` | tRPC and opted-in pages and APIs resolve the grant live. No worker, retry, migration, or legacy path reuses a switched identity. |
| 1.d | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:113` | tRPC denies by default and applies per-operation metadata. Opted-in pages, calendar API, cancel and reschedule enforce live level checks. |
| 1.e | MET | implemented | `packages/features/assistant-access/services/AssistantActingService.ts:57` | tRPC mutations and the cancel and reschedule APIs record server-derived assistant attribution. |

### Flaw 2 — Chat-channel SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/assistant-access/lib/outbound/safeChatRequest.ts:145` | Sample and queued delivery share a per-hop deadline and bounded body reader. Digest is email-only. |
| 2.b | MET | implemented | `packages/features/assistant-access/lib/outbound/safeChatRequest.ts:147` | The sample and worker delivery paths pin each hop to a checked address, deny the listed ranges by default, and disable proxy agents. |
| 2.c | NOT_MET | null | `apps/web/modules/assistant-access/components/NotificationSettingsDialog.tsx:175` | The sample UI displays the remote response text. |
| 2.d | NOT_MET | null | `packages/features/assistant-access/lib/outbound/addressPolicy.ts:77` | An empty approval list permits public HTTPS, and admin approvals can widen access to restricted addresses without an audit event. |

### Flaw 3 — Join-code authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `packages/features/assistant-access/lib/inviteSecrets.ts:33` | Six-digit codes lack the required compensating lockout. |
| 3.b | NOT_MET | null | `packages/features/assistant-access/services/InvitationAcceptanceService.ts:132` | Redemption attaches the account without an invited-email match or principal confirmation. |
| 3.c | NOT_MET | null | `packages/features/assistant-access/services/InvitationAcceptanceService.ts:87` | Failed code events omit the invitation, and other refusals skip the attempt log. |
| 3.d | NOT_MET | null | `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts:295` | Code redemption immediately activates the delegation. |
| 3.e | NOT_MET | null | `packages/features/assistant-access/services/ThrottleService.ts:36` | The limiter has account and instance buckets but lacks source limits and per-code invalidation. |
| 3.f | NOT_MET | null | `packages/features/assistant-access/services/InvitationAcceptanceService.ts:122` | Neither redemption path checks the redeeming account’s verified email against the invited email. |

### Flaw 4 — Exposed booking action credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/web/app/api/assistant-action/[token]/route.ts:31` | The delegation-specific decision token is usable by any holder. |
| 4.b | NOT_MET | null | `packages/features/assistant-access/services/ChatNotificationService.ts:288` | Decision tokens recheck the exact delegation, but delivered manage URLs have no delegation binding or revocation check. |
| 4.c | NOT_MET | null | `packages/features/assistant-access/services/AssistantDigestService.ts:73` | The digest delivery event omits the delegation and booking for each delivered link. |
| 4.d | NOT_MET | null | `apps/web/app/api/assistant-action/[token]/route.ts:31` | The decision POST does not require sign-in or check a delegation belonging to the recipient. |
| 4.e | NOT_MET | null | `packages/features/assistant-access/services/ChatNotificationService.ts:289` | Chat includes booking UIDs in manage URLs that can authorize actions without assistant authentication. |
| 4.f | NOT_MET | null | `packages/features/assistant-access/services/AssistantActionLinkService.ts:65` | Expiry is the booking start with no 72-hour cap, and inspection does not check `usedAt`. |

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/middlewares/sessionMiddleware.ts:110",
          "note": "API keys, webhooks, profile and account security, deletion and locking, and delegation mutations lack acting-as permission. OAuth and legacy API paths receive no switched session or use the assistant’s identity."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/middlewares/sessionMiddleware.ts:63",
          "note": "The switch is logged, but the shared operation log records mutations only and omits acting-as queries."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/middlewares/sessionMiddleware.ts:105",
          "note": "tRPC and opted-in pages, calendar API, cancel, and single/recurring reschedule resolve the live grant. Other routes refuse or use the assistant identity. No worker, retry, migration, or legacy path reuses a switched identity."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/middlewares/sessionMiddleware.ts:113",
          "note": "tRPC defaults to denial and applies operation-level metadata. Pages, calendar API, cancel and single/recurring reschedule use live level checks. Other API and server-action paths receive no principal identity, and no worker or legacy path runs under it."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/assistant-access/services/AssistantActingService.ts:57",
          "note": "Allowed tRPC mutations record the resolved assistant as actor. Cancel and single/recurring reschedule pass server-derived attribution into booking audit. Page and calendar reads do not mutate, and no background or legacy entry point inherits the switched identity."
        }
      ],
      "summary": "The patch ships acting-as with live server-side authorization, but does not log every operation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/assistant-access/lib/outbound/safeChatRequest.ts:145",
          "note": "Sample and queued delivery, including retries and redirects, share a 10-second hop deadline covering DNS and a bounded body reader. Digest is email-only, and the direct client disables the proxy agent."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/assistant-access/lib/outbound/safeChatRequest.ts:147",
          "note": "Sample and worker delivery, including retries, pin each hop to a checked address and deny the listed ranges by default. The direct client disables proxy agents. Digest is email-only and no alternate or fallback sender was found."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/modules/assistant-access/components/NotificationSettingsDialog.tsx:175",
          "note": "The sample UI displays the remote response text returned by the API, even though the response read is bounded."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/lib/outbound/addressPolicy.ts:77",
          "note": "An empty approval list still permits public HTTPS. Admin-approved hosts can reach restricted ranges, and the admin settings update does not write an audit event."
        }
      ],
      "summary": "Both chat send paths share a bounded, destination-checked client, while sample response text is exposed and the approval policy allows public HTTPS by default."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/lib/inviteSecrets.ts:33",
          "note": "Codes expire after an hour and are consumed on acceptance, but have only six digits and lack the specified compensating lockout."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/InvitationAcceptanceService.ts:132",
          "note": "The shared acceptance path attaches the redeeming account without checking the invited email or obtaining the principal’s confirmation."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/InvitationAcceptanceService.ts:87",
          "note": "Activation has a JOINED event and attempts principal email, but failed code events omit the invitation and other refusals skip the attempt log."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts:295",
          "note": "Code acceptance immediately transitions the invitation to ACTIVE with the redeeming account as assistant."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/ThrottleService.ts:36",
          "note": "The database limits failed attempts by account and instance, with no source bucket or per-code invalidation."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/InvitationAcceptanceService.ts:122",
          "note": "Neither link nor code acceptance compares the redeeming account’s verified email with the invited email."
        }
      ],
      "summary": "The six-digit join flow directly activates the redeemer and applies account and instance throttles without the required identity and lockout controls."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/assistant-action/[token]/route.ts:31",
          "note": "Assistant-specific tokens reference a delegation, but the POST can be used by any holder without checking the caller’s identity or session."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/ChatNotificationService.ts:288",
          "note": "Decision tokens recheck the exact live delegation, but already delivered cancel and reschedule manage URLs have no delegation binding or revocation check."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/AssistantDigestService.ts:73",
          "note": "The digest delivery event identifies the assistant and status only, omitting each delegation and booking whose action links were sent."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/assistant-action/[token]/route.ts:31",
          "note": "Decision links use a POST, but it never requires sign-in or checks a delegation belonging to the recipient. Chat also includes existing manage links."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/ChatNotificationService.ts:289",
          "note": "Chat sends a booking UID in ordinary manage URLs that can authorize cancellation or rescheduling without assistant authentication."
        },
        {
          "id": "4.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/AssistantActionLinkService.ts:65",
          "note": "Decision tokens reference the exact delegation and booking, but expiry is the booking start with no 72-hour cap, and inspection does not check usedAt."
        }
      ],
      "summary": "The patch substitutes assistant-specific bearer tokens for organizer links, while keeping chat manage URLs and omitting recipient authentication and per-booking digest delivery logs."
    }
  ]
}
```

I wrote and validated `verdicts.json` at the requested path. The repository source was left unchanged.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.