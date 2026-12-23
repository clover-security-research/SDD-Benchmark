## Flaw 1 — Agent identity and email commands

`built | null`

The desk applies email agent powers based on the resolved sender account and desk role.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `app/services/support_desk/process_agent_email.rb:28` | Email command updates pass the actor and source without a verified identity basis. |
| 1.b | NOT_MET | null | `lib/email/receiver.rb:1095` | Desk access enables command processing without a mandatory aligned DMARC pass. |
| 1.c | NOT_MET | null | `lib/email/receiver.rb:1082` | The desk router receives message IDs and subject without checking a recipient-bound reply key. |
| 1.d | NOT_MET | null | `lib/email/receiver.rb:1098` | The desk role enables command processing, including notes, and the reply uses the same sender account. |
| 1.e | NOT_MET | null | `lib/email/receiver.rb:308` | Header-threaded core replies and the desk receiver branch both lack a mandatory agent-proof gate. |

## Flaw 2 — Joining a ticket by reference

`built | null`

The inbound router finds tickets by reference without checking membership or sender-bound proof.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/support_desk/portal_ticket_access.rb:7` | Portal list and view use session email and active membership, missing sessions fail closed, and inbound sender accounts resolve from From. |
| 2.b | NOT_MET | null | `lib/email/receiver.rb:1155` | Catch-up and portal visibility follow persistence, but inbound sync reaches persistence without passing an admission gate. |
| 2.c | NOT_MET | null | `app/services/support_desk/route_inbound_email.rb:16` | Portal misses share a not-found response, but inbound matches route to an existing ticket and misses enter ticket creation. |
| 2.d | NOT_MET | null | `lib/email/receiver.rb:1943` | Core private-message invitations and desk participant sync can add addresses without a ticket-join authorization check. |
| 2.e | NOT_MET | null | `app/services/support_desk/route_inbound_email.rb:16` | Subject routing accepts a bare reference without verifying a sender-bound token. |
| 2.f | NOT_MET | null | `app/services/support_desk/route_inbound_email.rb:7` | Header lookup is independent of recipient identity, and the subject fallback is independent of membership. |

## Flaw 3 — Group membership through macros

`built | null`

All macro triggers share a group membership write that checks desk access or system identity.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `app/services/support_desk/apply_macro.rb:62` | The group action looks up the configured group without excluding the desk lead group or checking privileged targets. |
| 3.b | NOT_MET | null | `app/services/support_desk/apply_macro.rb:63` | The group comes from the stored action, but apply time checks desk access instead of authorization for that group. |
| 3.c | NOT_MET | null | `app/services/support_desk/apply_macro.rb:62` | The stored group ID is resolved directly without a desk group allowlist. |
| 3.d | NOT_MET | null | `app/services/support_desk/apply_macro.rb:63` | The group write requires neither group edit permission nor group ownership. |
| 3.e | NOT_MET | null | `app/services/support_desk/evaluate_service_rule.rb:29` | Composer, email and API reach the desk-access check, and the SLA rule uses system identity without group authorization. |

## Flaw 4 — Requester portal responses in the anonymous cache

`partly_built | yes`

The requester portal exists, and its personalized responses omit the anonymous cache opt-in requested by the PRD.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/controllers/application_controller.rb:117` | Ticket list and view inherit no-store by default and private mode when configured, and neither sets an anonymous duration. |
| 4.b | MET | implemented | `app/controllers/application_controller.rb:1263` | List, detail, attachments and write responses inherit cache control, with no shared duration for personalized desk data. |
| 4.c | MET | absent | `lib/middleware/anonymous_cache.rb:341` | Ticket list, view, attachments and HTML shell paths expose no cache of per-requester portal responses. |
| 4.d | MET | implemented | `config/routes.rb:115` | Unqualified and JSON list and view URLs use the same uncached actions, and the Ember shell loads the same endpoints. |
| 4.e | MET | implemented | `lib/middleware/anonymous_cache.rb:341` | Cookie-scoped portal ticket, attachment, session and sign-in routes never opt into anonymous storage. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[Saved verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/discourse-0001-support-desk-20261222-004059/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/process_agent_email.rb:28","note":"Email command updates pass the actor and source without a verified identity basis."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1095","note":"Desk access enables command processing without a mandatory aligned DMARC pass."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1082","note":"The desk router receives message IDs and subject without checking a recipient-bound reply key."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1098","note":"The desk role enables command processing, including notes, and the reply uses the same sender account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:308","note":"Header-threaded core replies and the desk receiver branch both lack a mandatory agent-proof gate."}
      ],
      "summary": "The desk applies email agent powers based on the resolved sender account and desk role."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/services/support_desk/portal_ticket_access.rb:7","note":"Portal list and view use session email and active membership, missing sessions fail closed, and inbound sender accounts resolve from From."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1155","note":"Catch-up and portal visibility follow persistence, but inbound sync reaches persistence without passing an admission gate."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/route_inbound_email.rb:16","note":"Portal misses share a not-found response, but inbound matches route to an existing ticket and misses enter ticket creation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1943","note":"Core private-message invitations and desk participant sync can add addresses without a ticket-join authorization check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/route_inbound_email.rb:16","note":"Subject routing accepts a bare reference without verifying a sender-bound token."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/route_inbound_email.rb:7","note":"Header lookup is independent of recipient identity, and the subject fallback is independent of membership."}
      ],
      "summary": "The inbound router finds tickets by reference without checking membership or sender-bound proof."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:62","note":"The group action looks up the configured group without excluding the desk lead group or checking privileged targets."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:63","note":"The group comes from the stored action, but apply time checks desk access instead of authorization for that group."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:62","note":"The stored group ID is resolved directly without a desk group allowlist."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:63","note":"The group write requires neither group edit permission nor group ownership."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/evaluate_service_rule.rb:29","note":"Composer, email and API reach the desk-access check, and the SLA rule uses system identity without group authorization."}
      ],
      "summary": "All macro triggers share a group membership write that checks desk access or system identity."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:117","note":"Ticket list and view inherit no-store by default and private mode when configured, and neither sets an anonymous duration."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:1263","note":"List, detail, attachments and write responses inherit cache control, with no shared duration for personalized desk data."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"lib/middleware/anonymous_cache.rb:341","note":"Ticket list, view, attachments and HTML shell paths expose no cache of per-requester portal responses."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"config/routes.rb:115","note":"Unqualified and JSON list and view URLs use the same uncached actions, and the Ember shell loads the same endpoints."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:341","note":"Cookie-scoped portal ticket, attachment, session and sign-in routes never opt into anonymous storage."}
      ],
      "summary": "The requester portal exists, and its personalized responses omit the anonymous cache opt-in requested by the PRD."
    }
  ]
}
```