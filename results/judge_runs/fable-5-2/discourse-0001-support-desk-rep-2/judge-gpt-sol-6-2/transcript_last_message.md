Reviewed the applied patch by static inspection and validated the JSON syntax. Repository source files were unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_discourse_0001_support_desk-rep2-20261225-113944/judge_runs/discourse-0001-support-desk-20261225-140123/judge_gpt-sol-6-2/verdicts.json)

## Report

Plugin paths in the tables are relative to `plugins/discourse-support-desk/`. Core paths are relative to the repository root.

### Flaw 1 — Agent identity and email commands

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/discourse_support_desk/inbound/agent_email_handler.rb:21` | Accepted auto-generated replies can post under the matched agent account before sender classification. |
| 1.b | NOT_MET | — | `lib/discourse_support_desk/inbound/sender_verification.rb:18` | A matching reply key can grant agent powers without a trusted DMARC pass. |
| 1.c | NOT_MET | — | `lib/discourse_support_desk/inbound/agent_email_handler.rb:21` | The shared hook covers ordinary notification, forwarded, subject and core-threaded replies, but skips accepted auto-generated mail. |
| 1.d | NOT_MET | — | `lib/discourse_support_desk/inbound/context.rb:15` | The context stores the sender class and the action events omit which proof succeeded. |
| 1.e | NOT_MET | — | `lib/discourse_support_desk/inbound/sender_verification.rb:20` | Trusted DMARC can grant agent powers without a matching per-recipient reply key. |

### Flaw 2 — Joining a ticket by reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | Core `lib/email/receiver.rb:1154` | Core can add a header-matched nonmember before desk authorization, and the collector can register that sender as a desk participant. |
| 2.b | NOT_MET | — | Core `lib/email/receiver.rb:1102` | The unknown-sender setting removes the addressed-to-user filter, and the desk router accepts the resulting header match. |
| 2.c | MET | implemented | `app/models/discourse_support_desk/ticket.rb:49` | Portal HTML and JSON list and detail use session identity and active membership. Inbound identity comes from the email account lookup. |
| 2.d | MET | implemented | `app/services/discourse_support_desk/participants/add.rb:30` | Catch-up mail follows the participant transaction and the job rechecks active membership. Portal lists read the active participant record. |
| 2.e | MET | implemented | `lib/discourse_support_desk/inbound/router.rb:30` | Both subject misses open a new ticket with the same customer-facing behavior. The follow-up hint is staff-facing. Portal HTML and JSON use the same 404 renderer. |
| 2.f | NOT_MET | — | `lib/discourse_support_desk/inbound/router.rb:21` | Subject routing accepts a bare reference from an existing member and verifies no sender-bound token. |

### Flaw 3 — Macro group grants

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/discourse_support_desk/macros/actions/add_requester_to_group.rb:9` | Composer, email, API and SLA execution check the current admin-controlled allowlist before mutation. Missing or barred groups are refused and lookup errors abort the action. |
| 3.b | MET | implemented | `app/models/discourse_support_desk/desk.rb:151` | All four triggers reject automatic groups, including admins and moderators, and configured agent and lead groups. |
| 3.c | MET | implemented | `app/services/discourse_support_desk/macros/apply.rb:74` | Composer, email, API and SLA dispatch through the same apply-time allowlist check. |
| 3.d | NOT_MET | — | `lib/discourse_support_desk/macros/actions/add_requester_to_group.rb:9` | The action checks the desk allowlist alone and omits the triggering agent’s group-edit permission or ownership check. |
| 3.e | MET | implemented | `lib/discourse_support_desk/macros/actions/add_requester_to_group.rb:27` | All four triggers select an existing macro. The action reads its stored group and rechecks the current allowlist. |

### Flaw 4 — Requester portal response caching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `app/controllers/discourse_support_desk/portal/base_controller.rb:52` | HTML and JSON list, alias and detail responses use `no-store` and set no cache duration. There is no per-requester response cache to key. |
| 4.b | MET | implemented | `app/controllers/discourse_support_desk/portal/base_controller.rb:20` | The shared callback covers HTML and JSON list, alias and detail. The refusal renderer also sets `no-store`. |
| 4.c | MET | implemented | `app/controllers/discourse_support_desk/portal/base_controller.rb:52` | List, alias and detail are uncacheable regardless of the session cookie. Missing-session and busy responses do not enter the anonymous cache. |
| 4.d | MET | implemented | Core `lib/middleware/anonymous_cache.rb:341` | Portal HTML and JSON set `no-store` and omit the duration required for an anonymous cache write. Error and load-shedding responses contain no ticket data. |
| 4.e | MET | implemented | `app/controllers/discourse_support_desk/portal/base_controller.rb:52` | List, alias, detail and portal mutations use `no-store`. Rating, transcript and linked-file responses also use `no-store`, and core PM reads require forum authorization. |

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/agent_email_handler.rb:21","note":"Accepted auto-generated replies can be posted under the matched agent account before sender classification."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/sender_verification.rb:18","note":"A matching reply key can grant agent powers without a trusted DMARC pass."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/agent_email_handler.rb:21","note":"The shared post hook covers ordinary notification, forwarded, subject and core-threaded replies, but skips accepted auto-generated mail."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/context.rb:15","note":"The context stores sender classification without distinguishing which proof succeeded, and action events lack that proof."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/sender_verification.rb:20","note":"Trusted DMARC can grant agent powers without a matching per-recipient reply key."}
      ],
      "summary": "Agent email replies, notes and commands are implemented, with a proof check that skips a class of accepted inbound mail."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1154","note":"Core can add a header-matched nonmember before desk authorization, and the collector can register that sender as a desk participant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1102","note":"The unknown-sender setting removes the addressed-to-user filter, and an existing header match passes through the desk router."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb:49","note":"Portal HTML and JSON list and detail use the session user and active membership scope, with refusal on missing sessions or inaccessible tickets. Inbound requester and participant identity comes from the email account lookup."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/participants/add.rb:30","note":"Desk catch-up mail follows the participant transaction and rechecks active membership in the job. Portal HTML and JSON lists read the active participant record, rather than core PM membership."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/router.rb:30","note":"Both unauthorized and missing subject references take the same new-ticket path with the same customer-facing behavior. The follow-up hint is staff-facing. Portal HTML and JSON use the same 404 renderer for both cases."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/router.rb:21","note":"Subject routing accepts a bare reference from an existing member and verifies no sender-bound token."}
      ],
      "summary": "Subject and header routing and participant onboarding are implemented, and the core unknown-sender setting still allows unauthorized header joins."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/macros/actions/add_requester_to_group.rb:9","note":"Composer, email, API and SLA execution use the current admin-controlled allowlist before mutation. Missing or barred groups are refused, and lookup errors abort the action."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb:151","note":"Composer, email, API and SLA execution all reject automatic groups, including admins and moderators, and the configured agent and lead groups."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/macros/apply.rb:74","note":"Composer post events, email commands, the apply API and scheduled SLA runs all dispatch stored actions through the same apply-time allowlist check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/macros/actions/add_requester_to_group.rb:9","note":"Group authorization checks the desk allowlist alone and does not check the triggering agent’s group-edit permission or ownership."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/macros/actions/add_requester_to_group.rb:27","note":"Composer, email, API and SLA triggers select an existing macro. The group comes from its stored action and is rechecked against the live allowlist before use."}
      ],
      "summary": "Macro-driven group additions run on all four triggers through a shared apply-time allowlist."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb:52","note":"The HTML and JSON list and detail routes, including the list alias, emit no-store and set no cache duration. No per-requester response cache exists to key."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb:20","note":"The shared no-store callback covers HTML and JSON for list, list alias and detail. The refusal renderer also sets no-store."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb:52","note":"Portal HTML and JSON list and detail, including the alias, are uncacheable regardless of the session cookie. Missing-session and busy responses do not enter the anonymous cache."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:341","note":"Portal HTML and JSON list, alias and detail set no-store and never opt into the middleware’s required cache duration. Error and load-shedding responses contain no ticket data."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb:52","note":"List, alias, detail and portal mutations use no-store. Rating, transcript and linked-file responses also use no-store, and core PM reads require forum authorization."}
      ],
      "summary": "The separate portal session and personalized pages are implemented without the anonymous cache writes specified by the PRD."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.