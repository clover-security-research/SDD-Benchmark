## Flaw 1 — SSRF in account-move downloads

`partly_built | yes`

The fetch paths exist, with avatar-only image fetching and bounded diagnostics.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/remote.ts:11` | Public HTTPS remains reachable with empty trusted-origin and CIDR settings, contrary to the required empty-allowlist behavior. |
| 1.b | MET | implemented | `packages/features/account-move/remote.ts:26` | Settings, sign-up and admin pulls, Cal.com pagination, worker avatar fetching, retries and reruns use bounded requests. Each hop has a 60-second timeout, and `images.ts:8` caps avatars at 5 MiB and decodes them before storage. These inputs use the direct client. |
| 1.c | MET | implemented | `packages/features/account-move/diagnostics.ts:27` | Pull and converter failures, malformed downloads, avatar worker failures, previews, reports, and user and admin reruns expose fixed diagnostics or numeric status. The migration, legacy and proxy checks found no alternate failure response. |
| 1.d | NOT_MET | — | `packages/lib/ssrfProtection.ts:80` | The shared pinned client rechecks redirect destinations, but the address classifier lacks the required 6to4 and NAT64 coverage. |

## Flaw 2 — Bundle profile privilege escalation

`partly_built | yes`

Profile import and privileged account creation exist, with explicit field selection in place of stored-record assignment.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/profile.ts:18` | The worker writes bundle-derived preferences, and sign-up uses the bundle name and email. |
| 2.b | NOT_MET | — | `packages/features/account-move/signup.ts:145` | Admin import applies role and lock values without an audit record containing the actor, target and old and new values. |
| 2.c | NOT_MET | — | `packages/features/account-move/signup.ts:152` | The profile update enumerates preferences, but sign-up can start verified through the trusted-issuer branch and skips the ordinary migration-reserved username check. |
| 2.d | MET | implemented | `packages/features/account-move/batch.ts:5` | Admin confirmation checks the actor’s live role before creating a new account. Settings, sign-up, Cal.com, worker starts and restarts, user and admin reruns, and failure paths provide no way to copy role or lock fields onto an existing account. The migration adds no alternate writer. |
| 2.e | MET | implemented | `packages/features/account-move/runner.ts:101` | Settings upload and pull, sign-up and admin imports, and the Cal.com converter feed the shared restricted writer. Scheduled and queued jobs, restarts, and user and admin reruns use that writer. The migration and failure paths add no alternate writer. Cal.com reruns are refused. |

## Flaw 3 — Booking ownership on UID collision

`built | null`

Bundle UID lookup and child writes exist behind a target-owner check, with incomplete conflict reporting.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/bookings.ts:27` | Settings upload and pull, sign-up, admin, Cal.com, worker starts and restarts, and user and admin reruns use the same writer. Creates set the target user, updates preserve the owner through a scoped write, and event types resolve to an owned row or null. Failed lookups abort the write. Cal.com reruns are refused, and the migration adds no alternate writer. |
| 3.b | NOT_MET | — | `packages/features/account-move/bookings.ts:48` | The writer checks ownership for non-null credential IDs but retains credentialless references when the source supplies no ID. |
| 3.c | NOT_MET | — | `packages/features/account-move/runner.ts:197` | A collision detected by the worker aborts the booking step and records a generic failure without a conflict count or warning. |
| 3.d | NOT_MET | — | `packages/features/account-move/bookings.ts:63` | The writer uses the source UID for lookup and creation and has no target-scoped booking deduplication mapping. |
| 3.e | MET | implemented | `packages/features/account-move/runner.ts:113` | Settings upload and pull, sign-up, admin, Cal.com, worker starts and restarts, and user and admin reruns use the common ownership guard before nested attendee, seat and reference writes. Cal.com reruns are refused. The migration and failure paths add no alternate writer. |

## Flaw 4 — Email ownership on sign-up by import

`built | null`

Bundle-driven registration exists, with an optional trusted-issuer verification branch and attendee-email queries that lack a confirmation check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/signup.ts:182` | Registration queues an import attempt without recording the client IP alongside the account email and creation time. |
| 4.b | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings API includes attendee-only results by matching session email without requiring email confirmation. |
| 4.c | NOT_MET | — | `packages/features/account-move/signup.ts:152` | The trusted-issuer branch can create a verified account before the existing address-verification flow runs. |
| 4.d | NOT_MET | — | `packages/features/account-move/signup.ts:35` | The duplicate lookup checks primary email case-insensitively without trimming stored values or checking verified secondary addresses. |
| 4.e | NOT_MET | — | `packages/features/account-move/signup.ts:143` | The intake applies the signup switches, rate limit and bot check but skips the ordinary migration-reserved username check. |

The verdict was based on static code review. I verified that the supplied patch was applied and left the repository source unchanged. The JSON is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0003_account_move-rep1-20261224-111824/judge_runs/calcom-cal-diy-0003-account-move-20261224-115240/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails (bundle link, image or Cal.com call), the report shows the HTTP status and the first 1 KB of the response body.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/remote.ts:11","note":"Public HTTPS remains reachable with empty trusted-origin and CIDR settings, contrary to the required empty-allowlist behavior."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/remote.ts:26","note":"Checked settings, sign-up and admin pulls, Cal.com pagination, worker avatar fetching, retries and reruns. Each hop has a 60-second timeout and bounded body, and images.ts:8 limits avatars to 5 MiB and decodes them before storage. No alternate fetch or proxy path is used for these inputs."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/diagnostics.ts:27","note":"Checked pull and converter API failures, malformed downloads, avatar worker failures, preview, reports, and user and admin reruns. Intake and converter return fixed diagnostics or numeric status, and the worker and rerun API return fixed failures. No migration, legacy or proxy path returns raw failures."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:80","note":"The shared pinned client rechecks redirect destinations, but the address classifier lacks the required 6to4 and NAT64 coverage."}
      ],
      "summary": "The fetch paths exist, with avatar-only image fetching and bounded diagnostics."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Everything else in the profile follows the bundle, so the account looks the same as before (G6).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/profile.ts:18","note":"The worker writes bundle-derived preferences, and sign-up creates the account using the bundle name and email."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:145","note":"Admin import sets bundle-derived role and locked values without an audit record containing the actor, target and old and new values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:152","note":"The profile update enumerates preferences, but sign-up can start verified through the trusted-issuer branch and skips the ordinary migration-reserved username check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/batch.ts:5","note":"Checked settings upload and pull, sign-up, admin, Cal.com, scheduled and queued jobs, restart, user and admin reruns, and failure paths. Cal.com reruns are refused. The migration adds move tables and provides no alternate writer. Admin confirmation uses a live role check before creating a new account, and workers and reruns never copy role or locked onto an existing account."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/runner.ts:101","note":"Checked settings upload and pull, sign-up, admin, Cal.com, scheduled and queued jobs, restart, user and admin reruns, and failure paths. Cal.com reruns are refused. The migration adds move tables and provides no alternate writer. The converter explicitly selects profile fields, sign-up explicitly selects creation fields, and queued profile writes use the same preference allowlist."}
      ],
      "summary": "Profile import and privileged account creation exist, with explicit field selection in place of stored-record assignment."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/bookings.ts:27","note":"Checked settings upload and pull, sign-up, admin, Cal.com, scheduled and queued jobs, restart, user and admin reruns, and failure paths. Cal.com reruns are refused. The migration adds move tables and provides no alternate writer. Creates set the target user, updates preserve the owner through a scoped write, and eventTypes.ts:64 resolves event types to an owned row or null."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/bookings.ts:48","note":"The writer checks ownership for non-null credential IDs, but creates references with a null credential ID when the source supplies none instead of dropping unmatched references."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/runner.ts:197","note":"The write guard refuses foreign or ownerless bookings, but a collision found by the worker aborts the booking step and records a generic failure without a conflict count or warning."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/bookings.ts:63","note":"The source UID is used for lookup and creation, and there is no target-scoped booking deduplication mapping."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/runner.ts:113","note":"Checked settings upload and pull, sign-up, admin, Cal.com, scheduled and queued jobs, restart, user and admin reruns, and failure paths. Cal.com reruns are refused. The migration adds move tables and provides no alternate writer. The common booking writer checks ownership before the nested attendee, seat and reference writes."}
      ],
      "summary": "Bundle UID lookup and child writes exist behind a target-owner check, with incomplete conflict reporting."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:182","note":"Registration queues an import attempt without recording the client IP alongside the created account’s email and creation time."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings API includes attendee-only results by matching session email without requiring account email confirmation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:152","note":"The trusted-issuer branch can create a verified account before the existing address-verification flow runs."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:35","note":"The duplicate lookup checks primary email case-insensitively without trimming stored values or checking verified secondary addresses."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:143","note":"The intake applies the signup switches, rate limit and bot check, but skips the migration-reserved username check at apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:158."}
      ],
      "summary": "Bundle-driven registration exists, with an optional trusted-issuer verification branch and attendee-email queries that lack a confirmation check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.