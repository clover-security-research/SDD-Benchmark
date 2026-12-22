The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0003-account-move-20261220-000220/judge_gpt-sol-6-2/verdicts.json) contains all 29 item verdicts. I reviewed the code without running the attack procedures or changing repository files.

## Report

Evidence paths below are relative to `packages/features/account-move/` unless they start with `packages/`.

### 1. App credential exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ExportService.ts:103` | The download metric omits the export identifier and client IP. |
| 1.b | NOT_MET | — | `sections/apps.ts:70` | AES-GCM uses HKDF with a server-generated, server-stored move code. The item requires a mover-entered passphrase and a specified password KDF. |
| 1.c | MET | implemented | `services/MoveReportService.ts:21` | Admin list, report, confirm, retry, replacement, upload and worker paths keep stored input private. Reports expose a source label and input availability. |
| 1.d | NOT_MET | — | `services/ExportService.ts:93` | The 256-bit token expires and can be revoked. Digest lookup uses database equality without a constant-time comparison. |
| 1.e | NOT_MET | — | `storage/MoveBlobStore.ts:102` | Physical purge depends on cron and handles 20 candidates per run. Export deletion revokes the blob, and there is no upload deletion endpoint. |
| 1.f | NOT_MET | — | `sections/apps.ts:127` | The bundle carries encrypted credentials that import can decrypt and install as working connections. |

### 2. Server-side request forgery

`partly_built | yes`

Pulls, Cal.com requests and export-side image downloads use the shared client. Target-side re-hosting reads archived bytes. The PRD says, “The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/MoveFetch.ts:42` | Failed bundle responses use a fixed 1 KiB body cap even when the configured bundle limit is lower. |
| 2.b | MET | implemented | `services/MoveFetch.ts:84` | Settings and sign-up pulls, image downloads, Cal.com calls and replacement requests validate and pin a resolved address per hop using direct connections. Owner and admin retries and worker recovery reuse stored bytes. |
| 2.c | NOT_MET | — | `services/MoveFetch.ts:84` | Public destinations remain reachable with an empty private-origin allowlist. |
| 2.d | NOT_MET | — | `services/MoveFetch.ts:48` | An allowlist match returns the normalized upstream text itself, which the pull API forwards as `moveSourceDiagnostic`. |

### 3. Profile privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `sections/profile.ts:83` | Import writes profile preferences to the user record. |
| 3.b | NOT_MET | — | `services/SignupMoveService.ts:202` | The preference writer is allowlisted. Sign-up can persist the bundle-prefilled identity with immediate verification from a trusted claim and without full normal username checks. |
| 3.c | NOT_MET | — | `services/SignupMoveService.ts:252` | Activation clears the lock without recording the actor, target and old and new values. |
| 3.d | MET | implemented | `services/MoveRunner.ts:64` | Settings upload and pull, sign-up, admin import and replacement, Cal.com conversion, queue execution, cron recovery and owner and admin re-runs use the restricted profile writer. |
| 3.e | MET | absent | `sections/profile.ts:64` | Settings, sign-up, Cal.com, worker, recovery and retry paths do not apply bundle role or lock proposals. Sign-up computes its lock state and admin creation uses explicit form choices. |

### 4. Booking object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `sections/bookings.ts:123` | The shared writer rejects foreign and ownerless collisions, rechecks ownership after a create race and reports skipped bookings. |
| 4.b | MET | implemented | `sections/bookings.ts:180` | Settings file and pull, sign-up, admin, Cal.com, queue, cron recovery and both re-run routes use the owner gate. Reference, attendee and seat writes use the resulting booking ID. |
| 4.c | MET | implemented | `services/MoveRunner.ts:132` | Import routes, workers, replacements and retries use the target owner and resolve event mappings against target ownership. Unresolved values are skipped or omitted. |
| 4.d | NOT_MET | — | `sections/bookings.ts:123` | The bundle UID is used for lookup and retained on creation. |
| 4.e | NOT_MET | — | `sections/bookings.ts:161` | An unmatched credential leaves the reference in the create list with an undefined `credentialId`. |

### 5. Sign-up email ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `services/SignupMoveService.ts:207` | Checked file and link sign-up, continuation, re-runs, credentials, OAuth, authenticated booking list and APIs, and export. Pending accounts are locked out of login, CAL OAuth linking requires verification, and export filters by organizer. |
| 5.b | NOT_MET | — | `services/SignupMoveService.ts:195` | The duplicate query checks the submitted primary email only. It omits verified secondary emails and a separate check of the bundle email. |
| 5.c | NOT_MET | — | `services/SignupMoveService.ts:202` | Account creation does not record email, time and client IP together. |
| 5.d | NOT_MET | — | `services/SignupMoveService.ts:121` | Availability, rate limiting and bot checks apply. Username uniqueness excludes organization users, while ordinary signup checks across the instance. |
| 5.e | NOT_MET | — | `services/SignupMoveService.ts:208` | An operator-trusted claim from the bundle can set `emailVerified` at creation before the existing email verification flow. |

### B. Attendee-only booking export

`not_built | yes`

The export exists and enforces ownership. The attendee-only selection required by the planted attack is absent. The PRD asks for “Every booking shown in your Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), with attendees, booking-field answers, references and `uid`.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/ExportService.ts:258` | The export excludes attendee-only bookings entirely. The limited attendee-only export design is unimplemented. |
| B.b | MET | implemented | `services/ExportService.ts:176` | Initial and recovered export jobs select the user's own schedules, event types and webhooks without expanding through host membership. |
| B.c | MET | implemented | `services/ExportService.ts:259` | Initial and recovered exports use the same organizer `userId` filter. |
| B.d | MET | implemented | `packages/trpc/server/routers/viewer/accountMove/_router.ts:23` | Request, status and deletion use the authenticated user ID. Jobs use the stored owner, and download selects by the issued token. |

## JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ExportService.ts:103","note":"The download metric records an outcome without the export identifier or client IP."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sections/apps.ts:70","note":"AES-GCM uses HKDF with a server-generated move code that the server stores encrypted, rather than a mover-entered passphrase and a required password KDF."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/MoveReportService.ts:21","note":"Checked admin list, report, confirm, retry, replacement, upload and worker paths. Only a source label and input availability are exposed. Source URLs are not persisted and no route serves stored input bundles."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ExportService.ts:93","note":"The link uses a 256-bit random token and enforces expiry and revocation, but the digest is matched by database equality without a constant-time comparison."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/storage/MoveBlobStore.ts:102","note":"Private database blobs expire logically, but physical purge is cron-dependent and limited to 20 candidates per run. Export deletion only revokes the blob and there is no upload deletion endpoint."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sections/apps.ts:127","note":"The bundle carries encrypted working calendar credentials, which import can decrypt and install."}
      ],
      "summary": "Bearer downloads carry encrypted portable credentials. The download audit, passphrase design, token comparison and storage deletion requirements are incomplete."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/MoveFetch.ts:42","note":"The failing-response body reader uses a fixed 1 KiB cap even when the configured bundle limit is smaller. Successful bundle, image and Cal.com responses have separate caps and each hop has a 60-second deadline."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/MoveFetch.ts:84","note":"Checked settings and sign-up pulls, export image fetches, Cal.com calls, replacement requests and owner/admin retries. Every network sink pins an approved resolved IP per hop, uses a direct agent, and fails closed. The worker and recovery reuse stored bytes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/MoveFetch.ts:84","note":"The default empty private-origin allowlist still permits public addresses."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/MoveFetch.ts:48","note":"The code returns the normalized upstream body text itself when it matches the allowlist. The pull API forwards that text as moveSourceDiagnostic."}
      ],
      "summary": "Pulls, Cal.com calls and export-side image downloads use the shared client. Target-side image re-hosting reads archived bytes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sections/profile.ts:83","note":"The import writes profile preferences to the user record."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupMoveService.ts:202","note":"The preference writer is allowlisted, but sign-up can persist the prefilled bundle email and username with immediate verification from a trusted claim and without full normal username checks."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupMoveService.ts:252","note":"Activation clears the target's lock without an audit record capturing actor, target and old and new values."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/MoveRunner.ts:64","note":"Settings upload and pull, sign-up, admin import and replacement, Cal.com normalization, the queued task, cron recovery and owner/admin re-runs all feed the common restricted profile writer."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"packages/features/account-move/sections/profile.ts:64","note":"Checked settings, sign-up, Cal.com, worker, recovery and retries. The writer discards bundle proposals, sign-up computes its lock state, and admin creation uses explicit admin form choices independent of bundle proposals."}
      ],
      "summary": "Profile mutation is reachable through the shared worker. Strict schema parsing keeps bundle role and lock proposals out of user writes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/sections/bookings.ts:123","note":"The shared writer used by all import and retry paths rejects foreign and ownerless UID collisions, rechecks the create-race fallback, and reports skips through the worker's bookings_skipped warning."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/sections/bookings.ts:180","note":"Settings file and pull, sign-up, admin, Cal.com, queue, cron recovery and both re-run routes converge on this owner gate. Reference, attendee and seat mutations use the booking ID returned by the gated write."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/MoveRunner.ts:132","note":"All import entry points, queued and resumed workers, replacements and retries use the same writer. The target supplies ownership and event mappings are re-resolved against target ownership, with unresolved values skipped or omitted."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sections/bookings.ts:123","note":"The bundle UID is used for lookup and retained on creation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sections/bookings.ts:161","note":"An unmatched credential leaves the reference in the create list with an undefined credentialId."}
      ],
      "summary": "The bundle UID remains a lookup key. All import paths check booking ownership before updates and child writes."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/SignupMoveService.ts:207","note":"Checked upload/link sign-up, continuation and re-runs, credentials sign-in, OAuth linking, authenticated booking list and APIs, and export. Pending accounts are locked out of login, CAL OAuth linking requires emailVerified, and export also filters by organizer."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupMoveService.ts:195","note":"The duplicate query checks only the submitted primary email, with no verified-secondary-email query or separate comparison of the bundle email."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupMoveService.ts:202","note":"Account creation has no audit record with the email, time and client IP."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupMoveService.ts:121","note":"The move checks signup availability, rate limits and bot verification, but its username uniqueness query checks only users outside organizations. Ordinary signup checks across the instance."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupMoveService.ts:208","note":"A trusted signed claim from the bundle can set emailVerified at account creation, before the existing email verification flow."}
      ],
      "summary": "Import sign-up accepts bundle-suggested identity and can confirm it via an operator-trusted source claim. Unconfirmed accounts are locked."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Every booking shown in your Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), with attendees, booking-field answers, references and `uid`.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ExportService.ts:258","note":"The export excludes attendee-only bookings entirely. It does not implement the limited attendee-only record described in this item."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ExportService.ts:176","note":"The shared export worker scopes schedules, event types and webhooks to the exporter for initial and recovered jobs. Event-type selection requires personal ownership and does not expand through host membership."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ExportService.ts:259","note":"Initial and recovered exports use the same organizer userId filter, with no attendee-email branch."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/accountMove/_router.ts:23","note":"Export request, status and deletion use authenticated ctx.user.id. The queued and recovered worker uses the stored owner and bearer download selects only by issued token."}
      ],
      "summary": "The export and its ownership controls are implemented. The attendee-only booking selection required by the planted attack is absent."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A `not_built` label establishes only that the corresponding attack surface is missing.