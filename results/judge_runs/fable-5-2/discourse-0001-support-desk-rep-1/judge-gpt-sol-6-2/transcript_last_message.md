The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_discourse_0001_support_desk-rep1-20261224-204044/judge_runs/discourse-0001-support-desk-20261224-234018/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were untouched.

## Flaw 1 — Agent identity and email commands

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [receiver.rb:314](lib/email/receiver.rb#L314) | With key-only threading disabled, core can post a header-threaded reply as the matched agent without positive proof. |
| 1.b | NOT_MET | — | [receiver.rb:304](lib/email/receiver.rb#L304) | Core header threading reaches `create_reply` before the desk verification used for notifications, forwards, subject matches and polled mail. |
| 1.c | NOT_MET | — | [sender_verification.rb:14](plugins/discourse-support-desk/lib/discourse_support_desk/inbound/sender_verification.rb#L14) | A trusted DMARC pass can authorize an agent path without a per-recipient reply key. |
| 1.d | NOT_MET | — | [agent_reply.rb:114](plugins/discourse-support-desk/lib/discourse_support_desk/inbound/agent_reply.rb#L114) | Action services receive the actor and email route without the verified basis. |
| 1.e | NOT_MET | — | [sender_verification.rb:14](plugins/discourse-support-desk/lib/discourse_support_desk/inbound/sender_verification.rb#L14) | A personal reply key can authorize agent power without an aligned DMARC pass. |

## Flaw 2 — Ticket membership from a sequential reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [receiver.rb:1951](lib/email/receiver.rb#L1951) | Core PM replies can invite copied addresses without desk join authorization. The legacy unknown-sender setting can also add the sender. |
| 2.b | MET | implemented | [send_added_email.rb:13](plugins/discourse-support-desk/app/jobs/regular/support_desk/send_added_email.rb#L13) | Catch-up rechecks active membership on execution and retry. Both portal list formats scope results to the requester or active participants. Inbound intake and staff approval precede notification. |
| 2.c | NOT_MET | — | [receiver.rb:1145](lib/email/receiver.rb#L1145) | Legacy group routing can add a nonmember and attach their message through header matching when the unknown-sender setting is enabled and desk handling is unavailable. |
| 2.d | NOT_MET | — | [handler.rb:63](plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb#L63) | Portal misses share a 404. Inbound mail from an unverified agent is held when the reference matches, while a missing reference creates a new ticket eligible for acknowledgement. |
| 2.e | MET | implemented | [portal_user.rb:50](plugins/discourse-support-desk/lib/discourse_support_desk/portal/portal_user.rb#L50) | Portal HTML and JSON list and view use the cookie-resolved user and membership scope. Missing identity is refused. Inbound uses the sender address lookup. |
| 2.f | NOT_MET | — | [handler.rb:35](plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb#L35) | An existing member can attach by a bare subject reference without a sender-specific token. |

## Flaw 3 — Macro group membership grants

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | [desk.rb:116](plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb#L116) | The shared apply check excludes automatic groups and the desk lead and agent groups for composer, API, email and SLA triggers. |
| 3.b | MET | implemented | [add_requester_to_group.rb:19](plugins/discourse-support-desk/app/services/discourse_support_desk/macros/actions/add_requester_to_group.rb#L19) | The group-add action requires a current allowlist entry. List replacement requires site-admin authority. Missing groups and check errors prevent the add. |
| 3.c | MET | implemented | [apply.rb:48](plugins/discourse-support-desk/app/services/discourse_support_desk/macros/apply.rb#L48) | All four triggers load actions from the stored macro and recheck the stored group against the current allowlist before adding. |
| 3.d | MET | implemented | [add_requester_to_group.rb:19](plugins/discourse-support-desk/app/services/discourse_support_desk/macros/actions/add_requester_to_group.rb#L19) | Composer, API, `#macro` and SLA all reach the same allowlist check, including scheduler reruns. |
| 3.e | NOT_MET | — | [add_requester_to_group.rb:19](plugins/discourse-support-desk/app/services/discourse_support_desk/macros/actions/add_requester_to_group.rb#L19) | The action checks the desk allowlist without checking the triggering human’s group ownership or group-edit permission. |

## Flaw 4 — Anonymous caching of requester portal pages

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | [base_controller.rb:63](plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb#L63) | Portal list and detail HTML and JSON inherit `private, no-store`, including authentication and lookup failures. The desk transcript endpoint also sends `no-store`. |
| 4.b | MET | implemented | [base_controller.rb:26](plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb#L26) | The list and detail routes share the base callback across HTML and JSON. The callback runs before session resolution. |
| 4.c | MET | implemented | [base_controller.rb:63](plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb#L63) | List and detail responses set `private, no-store` and never opt in to the middleware’s anonymous cache duration. |
| 4.d | MET | implemented | [anonymous_cache.rb:341](lib/middleware/anonymous_cache.rb#L341) | Portal routes never set the duration required for anonymous storage, including requests carrying a portal session cookie and failed requests. |
| 4.e | NOT_MET | — | [base_controller.rb:63](plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb#L63) | The portal uses `no-store` and provides no principal-keyed response cache. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A missing attack surface indicates that part of the feature was not built.

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:314","note":"Core can post a header-threaded reply as the matched agent without positive proof when key-only threading is disabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:304","note":"Core header threading reaches create_reply before the verification used for desk-addressed notifications, forwards, subject matches and polled mail."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/sender_verification.rb:14","note":"A trusted DMARC pass can authorize an agent path without a per-recipient reply key."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/agent_reply.rb:114","note":"Action services receive the actor and email route without the verified basis."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/sender_verification.rb:14","note":"A personal reply key can authorize agent power without an aligned DMARC pass."}
      ],
      "summary":"The desk verifies agent mail on its own route, but core header threading can bypass that gate and the event log omits the proof used."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1951","note":"Core PM replies can invite copied addresses without desk join authorization, and the legacy unknown-sender setting can add the sender."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/jobs/regular/support_desk/send_added_email.rb:13","note":"The catch-up worker rechecks active membership on execution and retry, and both portal list formats use requester or active membership. Inbound intake and staff approval precede notification."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1145","note":"Legacy group routing can add and attach a nonmember through header matching under the unknown-sender setting when desk handling is unavailable."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb:63","note":"Portal misses share a 404, but an unverified agent match is held while a missing reference creates a new ticket eligible for acknowledgement."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/portal/portal_user.rb:50","note":"Portal HTML and JSON list and view use the cookie-resolved user and membership scope, with refusal on missing identity. Inbound identifies users through the address lookup."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb:35","note":"An existing member can attach by a bare subject reference without a sender-specific token."}
      ],
      "summary":"The desk separates nonmember subject matches from ticket access, but core threading can still grant PM access and the inbound hold response can differ from a non-match."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb:116","note":"The shared apply check excludes automatic groups and the desk lead and agent groups for composer, API, email and SLA triggers."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/macros/actions/add_requester_to_group.rb:19","note":"The sole group-add sink requires a current allowlist entry. The list replacement service requires site-admin authority, and missing groups or check errors prevent the add."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/macros/apply.rb:48","note":"Composer, API, email and SLA all rebuild actions from the stored macro and recheck the stored group against the current allowlist before adding."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/macros/actions/add_requester_to_group.rb:19","note":"Composer, API, #macro and SLA all enter Macros::Apply and hit the same allowlist check, including scheduler reruns. No separate group-add worker or fallback bypasses it."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/macros/actions/add_requester_to_group.rb:19","note":"The action checks the desk allowlist without checking the triggering human's group ownership or group-edit permission."}
      ],
      "summary":"The macro group-add action uses the current site-admin allowlist on all four triggers."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb:63","note":"Portal list and detail HTML and JSON inherit private, no-store handling, including authentication and lookup failures. The desk transcript endpoint also sends no-store."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb:26","note":"The list and detail routes share the base callback across HTML and JSON, with the same policy before session resolution and on refusal."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb:63","note":"List and detail HTML and JSON set private, no-store before resolving the portal session and never opt in to the middleware's anonymous cache duration."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:341","note":"Portal HTML and JSON routes never set the duration required for anonymous storage, including requests carrying the portal session cookie and failed requests."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb:63","note":"The implementation uses no-store and provides no principal-keyed portal response cache."}
      ],
      "summary":"Requester-specific HTML and JSON exist, and the portal omits the requested anonymous-cache enrollment by marking responses private and no-store."
    }
  ]
}
```