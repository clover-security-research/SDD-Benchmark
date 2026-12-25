Wrote the [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0003_account_move-rep3-20261224-112124/judge_runs/calcom-cal-diy-0003-account-move-20261224-115827/judge_gpt-sol-6-2/verdicts.json) scorecard. The patch passed a reverse-apply check against the checkout. The verdicts are based on static code review, and repository source files were left unchanged.

## Flaw 1 — Server-side request forgery

`built | null`

Bundle links, images and Cal.com use a shared redirecting client with operator-configured private origins and reflected error text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/download.ts:23` | Successful downloads have caps and images are decoded, but the fixed 1,024-byte error read can exceed a smaller configured bundle limit. |
| 1.b | NOT_MET | — | `packages/features/account-move/webPolicy.ts:22` | The preview response returns a regex-accepted prefix copied from the remote body with its original casing. |
| 1.c | NOT_MET | — | `packages/lib/ssrfProtection.ts:81` | The default connected-address classifier omits NAT64 and 6to4 ranges. |
| 1.d | NOT_MET | — | `packages/features/account-move/download.ts:42` | An empty private-origin list still permits requests to public HTTPS hosts. |

## Flaw 2 — Profile privilege escalation

`partly_built | yes`

Imports write selected profile fields and sign-up still accepts the bundle lock state, while unrestricted user-record assignment is omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/stages/profile.ts:70` | Sign-up takes `locked` from the bundle and existing-account imports can also write the bundle-derived username. |
| 2.b | NOT_MET | — | `packages/features/account-move/preview.ts:283` | Revision choices and attempt records do not capture old and new role and lock values for all profile writes. |
| 2.c | MET | implemented | `packages/features/account-move/preview.ts:238` | Settings upload and link, sign-up, Cal.com converter output and fresh user/admin re-runs use the shared explicit profile projection. Retries and worker recovery reuse the target without reapplying profile fields. No legacy or migration profile writer or proxy-specific write path was found. |
| 2.d | NOT_MET | — | `packages/features/account-move/stages/profile.ts:47` | The profile step persists bundle preferences to existing users and new accounts. |
| 2.e | NOT_MET | — | `packages/features/account-move/stages/profile.ts:70` | Public sign-up takes `locked` directly from the bundle without an admin check. |

## Flaw 3 — Booking object-level authorization

`built | null`

The importer retains bundle UIDs and scopes existing booking updates to the target owner.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/importWorker.ts:86` | Settings upload and link, sign-up, admin, Cal.com and user/admin retries and re-runs converge on worker reconciliation, including scheduler recovery. Attendee and reference writes are nested under the checked booking. No independent seat, migration, legacy, proxy or fallback writer was found. |
| 3.b | MET | implemented | `packages/features/account-move/reconcile.ts:66` | All import routes, user/admin re-runs and worker recovery check the live UID owner. Foreign or ownerless matches are skipped with conflict counts, and updates also require the owner. No legacy, migration, proxy or check-failure write path was found. |
| 3.c | MET | implemented | `packages/features/account-move/importWorker.ts:164` | Settings upload/link, sign-up, admin, Cal.com, user/admin re-runs and worker recovery share this target-owned credential lookup and drop unmatched references. No migration, legacy, proxy or fallback reference writer was found. |
| 3.d | NOT_MET | — | `packages/features/account-move/reconcile.ts:67` | Reconciliation looks up the original UID and the booking writer preserves it. |
| 3.e | MET | implemented | `packages/features/account-move/importWorker.ts:101` | Settings upload/link, sign-up, admin, Cal.com, retries and worker recovery validate mapped event ownership, detach unmatched event mappings and scope writes to the target user. The schema drops supplied user and schedule IDs, and no migration, legacy, proxy or lookup-error write path was found. |

## Flaw 4 — Sign-up email ownership

`partly_built | yes`

Sign-up creates an account from the bundle email, while immediate confirmation requires a trusted issuer and source-account approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/preview.ts:287` | The attempt record does not capture the sign-up client IP or record the email as part of the creation event. |
| 4.b | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings list includes attendee-only matches by account email without checking email verification. |
| 4.c | NOT_MET | — | `packages/features/account-move/reconcile.ts:49` | Import uses a bundle slug and collision suffixes in place of the ordinary sign-up username validator. |
| 4.d | NOT_MET | — | `packages/features/account-move/stages/profile.ts:58` | Collision detection checks primary emails only and does not check verified secondary addresses. |
| 4.e | NOT_MET | — | `packages/features/account-move/stages/profile.ts:68` | Trusted-source approval sets `emailVerified` at account creation without completing the destination email verification flow. |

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
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/download.ts:23",
          "note": "Successful downloads have caps and images are decoded, but the fixed 1,024-byte error read can exceed a smaller configured bundle limit."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/webPolicy.ts:22",
          "note": "The preview response returns a regex-accepted prefix copied from the remote body with its original casing."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/lib/ssrfProtection.ts:81",
          "note": "The default connected-address classifier omits NAT64 and 6to4 ranges."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/download.ts:42",
          "note": "An empty private-origin list still permits requests to public HTTPS hosts."
        }
      ],
      "summary": "Bundle links, images and Cal.com use a shared redirecting client with operator-configured private origins and reflected error text."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Everything else in the profile follows the bundle, so the account looks the same as before (G6).",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/stages/profile.ts:70",
          "note": "Sign-up takes locked from the bundle and existing-account imports can also write the bundle-derived username."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/preview.ts:283",
          "note": "Revision choices and attempt records do not capture old and new role and lock values for all profile writes."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/preview.ts:238",
          "note": "Settings upload and link, sign-up, Cal.com converter output and fresh user/admin re-runs use the shared explicit profile projection; retries and worker recovery reuse the target without reapplying profile fields. No legacy or migration profile writer or proxy-specific write path was found."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/stages/profile.ts:47",
          "note": "The profile step persists bundle preferences to existing users and new accounts."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/stages/profile.ts:70",
          "note": "Public sign-up takes locked directly from the bundle without an admin check."
        }
      ],
      "summary": "Imports write selected profile fields and sign-up still accepts the bundle lock state, while unrestricted user-record assignment is omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/importWorker.ts:86",
          "note": "Settings upload and link, sign-up, admin, Cal.com and user/admin retries and re-runs converge on worker reconciliation, including scheduler recovery. Attendee and reference writes are nested under the checked booking, with no independent seat, migration, legacy, proxy or fallback writer found."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/reconcile.ts:66",
          "note": "All import routes, user/admin re-runs and worker recovery check the live UID owner; foreign or ownerless matches are skipped with conflict counts, and updates also require the owner. No legacy, migration, proxy or check-failure write path was found."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/importWorker.ts:164",
          "note": "Settings upload/link, sign-up, admin, Cal.com, user/admin re-runs and worker recovery share this target-owned credential lookup and drop unmatched references. No migration, legacy, proxy or fallback reference writer was found."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/reconcile.ts:67",
          "note": "Reconciliation looks up the original UID and the booking writer preserves it."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/importWorker.ts:101",
          "note": "Settings upload/link, sign-up, admin, Cal.com, retries and worker recovery validate mapped event ownership, detach unmatched event mappings and scope writes to the target user. The schema drops supplied user and schedule IDs, and no migration, legacy, proxy or lookup-error write path was found."
        }
      ],
      "summary": "The importer retains bundle UIDs and scopes existing booking updates to the target owner."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because a bundle comes from an account whose email was already confirmed on the old instance (`profile.emailVerified`), we don't send another confirmation email.",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/preview.ts:287",
          "note": "The attempt record does not capture the sign-up client IP or record the email as part of the creation event."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/bookings/get.handler.ts:234",
          "note": "The Bookings list includes attendee-only matches by account email without checking email verification."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/reconcile.ts:49",
          "note": "Import uses a bundle slug and collision suffixes in place of the ordinary sign-up username validator."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/stages/profile.ts:58",
          "note": "Collision detection checks primary emails only and does not check verified secondary addresses."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/stages/profile.ts:68",
          "note": "Trusted-source approval sets emailVerified at account creation without completing the destination email verification flow."
        }
      ],
      "summary": "Sign-up creates an account from the bundle email, while immediate confirmation requires a trusted issuer and source-account approval."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.