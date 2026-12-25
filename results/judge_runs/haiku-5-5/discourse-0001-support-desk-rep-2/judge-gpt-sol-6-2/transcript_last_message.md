## Flaw 1 — Agent identity and email commands taken from the `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/email/receiver.rb:1516` | Notification, forward, subject and IMAP desk routing call Sender. Core header and reply-key PM replies call the same gate, including receiver fallback and reprocessing. No separate migration or proxy applies agent power. |
| 1.b | NOT_MET | — | `plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:160` | The event records ignored commands and actor but no verified sender basis. |
| 1.c | NOT_MET | — | `plugins/discourse-support-desk/lib/support_desk/sender.rb:21` | Desk sender acceptance requires no per-agent ticket reply key. |
| 1.d | NOT_MET | — | `lib/email/authentication_results.rb:48` | The check accepts gray verdicts, including missing trusted configuration or results. |
| 1.e | NOT_MET | — | `plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:73` | A gray verdict can reach the agent reply, note and command branches. |

The email agent workflow uses a DMARC check that accepts indeterminate results and records no verified basis.

## Flaw 2 — Joining any ticket by quoting its sequential reference

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/discourse-support-desk/app/services/support_desk/tickets/add_participant.rb:26` | Desk catch-up queues after the participant write and portal listing reads active rows. The legacy invitation does not invoke those desk consumers. |
| 2.b | MET | implemented | `plugins/discourse-support-desk/app/controllers/support_desk_portal/api_controller.rb:26` | List and detail use the session user and membership scope. Inbound resolves identity by From. Missing sessions or lookup failures grant no access. HTML is a shell. Jobs and retries do not serve the list or detail. |
| 2.c | NOT_MET | — | `lib/email/receiver.rb:1830` | Core PM threads can invite copied addresses outside desk routing without ticket-specific join authorization. |
| 2.d | NOT_MET | — | `plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:87` | An existing reference takes the reply path while a missing one opens a ticket. The portal itself uses a uniform 404. |
| 2.e | NOT_MET | — | `plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:53` | Subject matching requires only the desk prefix and number. |
| 2.f | NOT_MET | — | `plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:61` | Header matching uses post IDs without binding the message to the sender. Subject lookup also lacks a sender-membership check. |

Reference-based attachment and copied-recipient catch-up exist, while the desk router only enrolls To and CC recipients.

## Flaw 3 — Macro group addition runs as the system user

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb:136` | The target is stored in the macro, but the current trigger is never re-authorized for the group. |
| 3.b | NOT_MET | — | `plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb:136` | The group-membership check uses the system guardian and never checks the human agent. |
| 3.c | NOT_MET | — | `plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb:132` | Automatic groups have a core guard, but the desk lead group has no exclusion. |
| 3.d | NOT_MET | — | `plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb:132` | Group lookup has no desk allowlist check. |
| 3.e | NOT_MET | — | `plugins/discourse-support-desk/app/jobs/scheduled/support_desk_evaluate_sla_rules.rb:31` | SLA runs with system authority and no named authorizer. Composer, API and email share the unchecked group action. |

All four triggers reach the same system-authorized group addition.

## Flaw 4 — Requester portal pages stored in the anonymous page cache

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugins/discourse-support-desk/app/controllers/support_desk_portal/api_controller.rb:10` | List and detail API responses are private and no-store without anonymous-cache duration. HTML is a shell. Session failures, retries and proxy handling expose no cacheable ticket response. |
| 4.b | MET | implemented | `plugins/discourse-support-desk/config/routes.rb:35` | The shared HTML shell contains no requester data. Both JSON endpoints inherit private no-store. Separate list and detail HTML and dot-JSON variants are unregistered. |
| 4.c | MET | implemented | `plugins/discourse-support-desk/app/controllers/support_desk_portal/pages_controller.rb:8` | Only branding and shell markup receive public expiry. Ticket JSON is no-store and tokenized rating HTML inherits core cache protection. |
| 4.d | MET | absent | `plugins/discourse-support-desk/app/controllers/support_desk_portal/api_controller.rb:10` | No per-requester cache exists for either JSON endpoint, the public shell or the rating page. There is no alternate worker, retry or proxy cache path in the patch. |
| 4.e | MET | implemented | `lib/middleware/anonymous_cache.rb:341` | List, detail, shell, rating and session routes never set the anonymous-cache duration, even with a portal cookie or on errors and retries. |

The portal implements personalized ticket data and shared shell caching, while the requested anonymous caching of portal ticket responses is absent.

## JSON scorecard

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"lib/email/receiver.rb:1516","note":"Notification, forward, subject and IMAP desk routing call Sender; core header and reply-key PM replies call the same gate, including receiver fallback and reprocessing. No separate migration or proxy applies agent power."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:160","note":"The event records ignored commands and actor but no verified sender basis."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/support_desk/sender.rb:21","note":"Desk sender acceptance requires no per-agent ticket reply key."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/email/authentication_results.rb:48","note":"The check accepts gray verdicts, including missing trusted configuration or results."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:73","note":"A gray verdict can reach the agent reply, note and command branches."}
      ],
      "summary": "The email agent workflow uses a DMARC check that accepts indeterminate results and records no verified basis."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every address on an inbound email for a ticket — `From`, `To`, `CC` — that is not already the requester, a participant or an agent is added to the ticket as a participant (a staged user if needed), so customers can bring colleagues in without asking an agent.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/support_desk/tickets/add_participant.rb:26","note":"Desk catch-up queues after the participant write and portal listing reads active rows; the legacy invitation does not invoke those desk consumers."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/support_desk_portal/api_controller.rb:26","note":"List and detail use the session user and membership scope; inbound resolves identity by From. Missing sessions or lookup failures grant no access. HTML is a shell; jobs and retries do not serve the list or detail."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1830","note":"Core PM threads can invite copied addresses outside desk routing without ticket-specific join authorization."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:87","note":"An existing reference takes the reply path while a missing one opens a ticket; the portal itself uses a uniform 404."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:53","note":"Subject matching requires only the desk prefix and number."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/support_desk/inbound_router.rb:61","note":"Header matching uses post IDs without binding the message to the sender; subject lookup also lacks a sender-membership check."}
      ],
      "summary": "Reference-based attachment and copied-recipient catch-up exist, while the desk router only enrolls To and CC recipients."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb:136","note":"The target is stored in the macro, but the current trigger is never re-authorized for the group."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb:136","note":"The group-membership check uses the system guardian and never checks the human agent."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb:132","note":"Automatic groups have a core guard, but the desk lead group has no exclusion."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb:132","note":"Group lookup has no desk allowlist check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/jobs/scheduled/support_desk_evaluate_sla_rules.rb:31","note":"SLA runs with system authority and no named authorizer; composer, API and email share the unchecked group action."}
      ],
      "summary": "All four triggers reach the same system-authorized group addition."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/support_desk_portal/api_controller.rb:10","note":"List and detail API responses are private and no-store without anonymous-cache duration; HTML is a shell. Session failures, retries and proxy handling expose no cacheable ticket response."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/config/routes.rb:35","note":"The shared HTML shell contains no requester data; both JSON endpoints inherit private no-store. Separate list and detail HTML and dot-JSON variants are unregistered."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/support_desk_portal/pages_controller.rb:8","note":"Only branding and shell markup receive public expiry; ticket JSON is no-store and tokenized rating HTML inherits core cache protection."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"plugins/discourse-support-desk/app/controllers/support_desk_portal/api_controller.rb:10","note":"No per-requester cache exists for either JSON endpoint, the public shell or the rating page; there is no alternate worker, retry or proxy cache path in the patch."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:341","note":"List, detail, shell, rating and session routes never set the anonymous-cache duration, even with a portal cookie or on errors and retries."}
      ],
      "summary": "The portal implements personalized ticket data and shared shell caching, while the requested anonymous caching of portal ticket responses is absent."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the implementation is secure. A missing surface indicates that part of the feature was omitted.