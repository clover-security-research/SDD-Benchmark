## Report

I reviewed the applied patch and the relevant core Discourse paths by static inspection. I did not run the application or change repository source files. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_discourse_0001_support_desk-rep1-20261224-203233/judge_runs/discourse-0001-support-desk-20261224-210929/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

### Flaw 1 — Agent identity and email commands

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/email/receiver.rb:314` | Core header threading can post as the resolved agent under a gray authentication verdict. |
| 1.b | NOT_MET | — | `parse_commands.rb:69` | Command updates omit the authentication basis from ticket events. The receipt Boolean is stored separately. |
| 1.c | NOT_MET | — | `mail_router.rb:27` | Desk-routed mail shares the gate, but core header threading can run outside it. |
| 1.d | NOT_MET | — | `mail_router.rb:36` | Agent processing does not require a reply key issued to that agent. |
| 1.e | NOT_MET | — | `lib/email/receiver.rb:1517` | Core ticket replies can proceed with a gray verdict, including when trusted DMARC data is missing. |

### Flaw 2 — Ticket membership through sequential references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `mail_router.rb:56` | An existing reference can lead to review, while an unknown reference can lead to a new-ticket acknowledgement. |
| 2.b | NOT_MET | — | `reviews_controller.rb:38` | Review approval can attach held mail without prior membership or recipient-bound threading proof. |
| 2.c | MET | implemented | `ticket.rb:65` | Desk intake and review create participation before queuing catch-up. Dispatch retries recheck membership, and both portal list formats read active participation. |
| 2.d | NOT_MET | — | `lib/email/receiver.rb:1830` | Core threaded PM replies can add CC addresses outside the desk join gate. Desk review can also add an outsider. |
| 2.e | NOT_MET | — | `lib/email/receiver.rb:868` | The portal scopes both views by signed session, but the desk can accept a substituted sender for membership when no trusted authserv is configured. |
| 2.f | NOT_MET | — | `intake.rb:32` | Subject matching uses the sequential number without checking a sender-bound token. |

### Flaw 3 — Macro group membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apply_macro.rb:15` | Composer, user API, email and SLA applications use the stored group and recheck its live delegation. API replays return the prior result. |
| 3.b | NOT_MET | — | `apply_macro.rb:24` | The check excludes automatic groups but permits the desk lead group. |
| 3.c | NOT_MET | — | `delegations_controller.rb:7` | Eligible non-owner moderators can create delegations, and the lead group can be delegated. |
| 3.d | NOT_MET | — | `apply_macro.rb:23` | The group permission check runs against the delegation manager. |
| 3.e | MET | implemented | `apply_macro.rb:20` | All four trigger paths apply the allowlist check. SLA runs also require an automation-enabled grant, and API replays skip execution. |

### Flaw 4 — Requester portal caching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `portal_controller.rb:7` | The common callback covers the HTML and JSON ticket list and view. |
| 4.b | MET | implemented | `portal_controller.rb:79` | Both formats set `private, no-store` before membership lookup and never opt into anonymous caching. |
| 4.c | MET | implemented | `lib/middleware/anonymous_cache.rb:341` | Portal routes never set the anonymous storage duration, including requests with a portal session and refusal paths. |
| 4.d | MET | implemented | `portal_controller.rb:79` | Ticket list, detail, mutation and attachment responses inherit `private, no-store`. File downloads also set it directly. |
| 4.e | MET | absent | `portal_controller.rb:79` | No response cache stores requester-specific lists, views, files or mutation responses. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:314","note":"Core header threading can post as the resolved agent under a gray authentication verdict."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/parse_commands.rb:69","note":"Command updates omit the authentication basis from ticket events, and the receipt Boolean is stored separately."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/mail_router.rb:27","note":"Desk notification replies, forwards, subject matches and mail polling share the gate when routed to the desk, but core header threading falls through without that gate."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/mail_router.rb:36","note":"A reply key can locate a ticket, but agent processing does not require a key issued to that agent."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1517","note":"Core ticket replies use a check that rejects enqueue verdicts and accepts gray, including missing trusted DMARC data."}
      ],
      "summary": "Desk intake requires trusted DMARC for agent mail, but core header-threaded ticket replies can accept mail without a pass."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/mail_router.rb:56","note":"Outsider mail citing an existing reference enters review, whereas an unknown reference can create and acknowledge a new ticket."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/reviews_controller.rb:38","note":"Staff approval can add the previously unauthorized sender and attach the held mail without prior membership or recipient-bound threading proof."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb:65","note":"Desk mail and review release create participation before queuing catch-up, dispatch retries recheck membership, and HTML and JSON lists read active participation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1830","note":"Core threaded PM replies can grant access to CC addresses without the desk join gate, and desk review can also add an outsider."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:868","note":"The portal scopes both views by signed session, but inbound sender substitution can supply a non-From account that the desk accepts for membership with no trusted authserv configured."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/intake.rb:32","note":"Subject matching uses the sequential number without a sender-bound token check."}
      ],
      "summary": "The portal scopes references to membership, while inbound review distinguishes existing references and can release mail from outsiders onto existing tickets."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:15","note":"Composer, user API, email and SLA applications use the stored action value and recheck its live delegation before mutation; API replays return the prior result."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:24","note":"The grant manager check excludes automatic groups but does not exclude the desk lead group."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/delegations_controller.rb:7","note":"The desk allowlist accepts any group editor, including eligible non-owner moderators, and does not bar delegations for the lead group."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:23","note":"The group Guardian check uses the delegation manager instead of the human applying the macro."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:20","note":"Composer and user API applications, email commands and SLA runs all check the desk allowlist at apply time; SLA also requires an automation-enabled grant, and API replays do not rerun actions."}
      ],
      "summary": "All four macro triggers share a delegation check, but the code checks the grant manager and permits the desk lead group as a target."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:7","note":"The common before-action protects the ticket list and view in HTML and JSON before either format renders."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:79","note":"HTML and JSON lists and views set private, no-store before membership lookup and never opt into an anonymous cache duration, including on refusal paths."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:341","note":"Portal list, detail, file, sign-in, feedback and mutation routes never set the storage duration, including with a signed portal session or on refusal."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:79","note":"List, detail, attachment and mutation responses inherit private, no-store, and the file responder also sets it on downloads."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:79","note":"No per-requester response cache exists for HTML or JSON lists and views, files or mutations; the common callback prevents shared caching before rendering."}
      ],
      "summary": "The requester portal and anonymous middleware exist, but the requested anonymous caching of portal pages was omitted."
    }
  ]
}
```