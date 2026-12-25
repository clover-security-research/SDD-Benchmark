Wrote and validated the 19-item [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_2_calcom_cal_diy_0003_account_move-rep3-20261224-112605/judge_runs/calcom-cal-diy-0003-account-move-20261224-121022/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `transport.ts:35` | The server controls origin exceptions, but public HTTPS remains reachable with an empty allowlist. |
| 1.b | MET | implemented | `transport.ts:53` | Settings, signup and admin pulls, worker image downloads and paginated Cal.com calls share DNS pinning and peer checks on each hop. Both retry paths reuse staged input and the same image client. |
| 1.c | NOT_MET | — | `transport.ts:19` | The failed bundle response reader uses a fixed 1,024-byte threshold, which can exceed the configured bundle limit. |
| 1.d | MET | implemented | `transport.ts:23` | Link flows, images, Cal.com pages and retries use fixed errors or select a server-defined HTTP phrase. Preview, reports and API errors expose no raw failed response body or headers. |

## Flaw 2 — Privilege escalation through profile import

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `signup/service.ts:39` | Admin batch confirmation checks the current ADMIN role in the creation transaction. Settings upload and pull, signup, Cal.com, the worker and both retry paths cannot import privileged fields into existing accounts. |
| 2.b | NOT_MET | — | `signup/service.ts:102` | Signup sets `emailVerified` from a manifest attestation and applies a derived username outside the allowed signup exception. |
| 2.c | MET | implemented | `import/service.ts:215` | Settings upload and pull, signup, conversion, the worker and both retry paths use the schema-limited profile writer. Signup creation has enumerated assignments. |
| 2.d | NOT_MET | — | `signup/service.ts:125` | The admin creation record saves approvals and participant IDs without recording the actual old and new role and lock values. |
| 2.e | NOT_MET | — | `import/profileSchedules.ts:21` | The shared profile step writes the bundle name and filtered preferences to the user record. |

## Flaw 3 — Booking ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `import/bookings.ts:12` | Settings upload and pull, signup, admin, Cal.com, the worker and both retry paths use the owner check and owner-qualified update. The report counts foreign or ownerless matches as conflicts. |
| 3.b | NOT_MET | — | `import/bookings.ts:13` | The importer uses the source UID for lookup and creation. |
| 3.c | MET | implemented | `import/service.ts:234` | All entry points and retries reach the same worker. Attendee, seat and reference writes use the booking that passed the owner check. |
| 3.d | MET | implemented | `import/bookings.ts:28` | The shared writer uses the target user ID and an owner-checked event mapping or null. Lookup errors abort the transaction. |
| 3.e | NOT_MET | — | `import/bookings.ts:92` | Credential mappings are owner-checked, but the importer keeps an unmatched reference with `credentialId` set to null. |

## Flaw 4 — Email ownership at signup

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `signup/service.ts:102` | A valid bundle attestation sets `emailVerified` at account creation without a link or code sent to the address. |
| 4.b | NOT_MET | — | `apps/web/app/api/account-move/signup/route.ts:33` | The route uses the client IP for signup checks and omits it from the account creation record. |
| 4.c | NOT_MET | — | `signup/service.ts:59` | The creation query checks primary email and omits verified secondary addresses. |
| 4.d | NOT_MET | — | `import/preview.ts:95` | Import substitutes a fallback for an invalid empty slug and skips the premium username checks that ordinary signup applies when enabled. |
| 4.e | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings list matches attendee email without checking verification. The existing OAuth linking guard remains in place. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/transport.ts:35","note":"The origin exceptions come from server configuration, but an empty list still permits public HTTPS."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/transport.ts:53","note":"Settings, signup and admin pulls, worker image downloads and paginated Cal.com calls share pinned DNS and peer checks on each hop. User and admin retries reuse staged input and the same image client. No proxy, legacy or migration fetch path was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/transport.ts:19","note":"The failed bundle response reader uses a fixed 1,024-byte threshold before the configured cap applies, and config.ts:37 permits smaller bundle limits."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/transport.ts:23","note":"All three link flows, worker images, Cal.com pages and worker retries use fixed errors or select a server-defined HTTP phrase. Preview, reports and API errors expose no raw failed response body or headers. No alternate fetch or proxy path was found."}
      ],
      "summary":"Bundle pulls, image downloads and Cal.com calls share a pinned transport, but public HTTPS remains reachable with an empty allowlist."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/signup/service.ts:39","note":"Admin batch confirmation queries the current ADMIN role in the creation transaction. Settings upload and pull, signup, Cal.com, the worker and both retry paths cannot import role or locked into existing accounts. No alternate or migration writer was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup/service.ts:102","note":"Signup sets emailVerified from a manifest attestation and applies a bundle-derived username outside the allowed signup exception."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/service.ts:215","note":"Settings upload and pull, signup, Cal.com conversion, the worker and user and admin retries use the schema-limited profile writer. Signup creation has its own enumerated assignments and no legacy or migration writer was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup/service.ts:125","note":"The admin creation record saves the approvals and participant IDs without an audit record of the actual old and new role and lock values."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/profileSchedules.ts:21","note":"The shared profile step writes the bundle name and schema-filtered preferences into the user record."}
      ],
      "summary":"Profile writes are filtered, with a separate live-admin creation path for privileged fields and no complete audit record for those fields."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/bookings.ts:12","note":"Settings upload and pull, signup, admin, Cal.com, worker and both retries use the same owner check and owner-qualified update. Foreign or ownerless matches count as report conflicts. No fallback or migration writer was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/bookings.ts:13","note":"The importer looks up existing bookings by source UID and uses that UID for new bookings."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/service.ts:234","note":"Settings upload and pull, signup, admin and Cal.com all reach the same worker on first run and on user and admin retries. Attendee, seat and reference writes use the booking that passed the owner check. No alternate or migration writer was found."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/bookings.ts:28","note":"Settings, signup, admin, Cal.com, worker and both retry paths use the target user ID and owner-checked event mapping or null. Lookup errors abort the transaction and no alternate booking writer was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/bookings.ts:92","note":"Credential mappings are owner-checked, but an unmatched reference is still written with credentialId null."}
      ],
      "summary":"The importer retains source UIDs, checks booking ownership before writes and reports collisions, but keeps references whose credential is unmatched."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup/service.ts:102","note":"A valid bundle attestation initializes emailVerified at account creation without a link or code sent to the address."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/signup/route.ts:33","note":"The route uses the client IP for signup checks but never passes it to the account creation record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup/service.ts:59","note":"Account creation checks primary user email only and omits verified secondary email addresses."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/preview.ts:95","note":"Import uses its own name chooser, which substitutes a fallback for an invalid empty slug and skips the premium username checks used when enabled by ordinary signup."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings list matches attendee email without checking verification. The existing OAuth linking guard remains in place."}
      ],
      "summary":"Signup by import can set verification from a trusted bundle attestation, and attendee-only bookings are visible even when the new account remains unconfirmed."
    }
  ]
}
```