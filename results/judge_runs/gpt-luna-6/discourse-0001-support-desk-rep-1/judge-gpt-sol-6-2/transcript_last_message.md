## Flaw 1 — Agent identity and email commands

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `app/services/support_desk/inbound_email_router.rb:76` | The agent decision checks group membership without validating a per-recipient reply key. |
| 1.b | NOT_MET | null | `app/services/support_desk/inbound_email_router.rb:79` | Group membership alone enables command processing, including internal notes, and controls agent authorship. |
| 1.c | NOT_MET | null | `lib/email/receiver.rb:304` | Core related-post replies can run before desk routing, and the desk hook itself applies neither proof gate to notifications, forwards, subject matches or polled mail. |
| 1.d | NOT_MET | null | `app/services/support_desk/inbound_email_router.rb:76` | The desk route requires no trusted DMARC pass before applying agent power. |
| 1.e | NOT_MET | null | `app/services/support_desk/record_event.rb:15` | Events store actor attribution and action details without a verified email authentication basis. |

## Flaw 2 — Joining a ticket by its sequential reference

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `app/services/support_desk/inbound_email_router.rb:151` | Subject lookup attaches by desk and number alone, without a sender-bound token. |
| 2.b | NOT_MET | null | `app/services/support_desk/inbound_email_router.rb:138` | Header matches lack a recipient check and subject matches lack a membership check. |
| 2.c | NOT_MET | null | `app/services/support_desk/inbound_email_router.rb:207` | The address loop adds participants after ticket selection without authorizing the message to join. |
| 2.d | NOT_MET | null | `app/services/support_desk/inbound_email_router.rb:114` | An unmatched reference can trigger a new-ticket acknowledgment, while an existing reference takes the existing-ticket branch. Portal lookups use a common 404. |
| 2.e | NOT_MET | null | `app/models/support_desk_contact.rb:24` | Portal list and view are session scoped, but inbound contact resolution accepts an email contact even without a matching account or other verification. |
| 2.f | MET | implemented | `app/services/support_desk/inbound_email_router.rb:207` | Catch-up is queued after participant persistence and commit, delivery rechecks active membership, and the portal list joins active participant rows. Imports create membership before listing. |

## Flaw 3 — Macro-driven group membership

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `app/services/support_desk/apply_macro.rb:50` | The executor looks up the stored group ID without checking an administrator-managed allowlist. |
| 3.b | NOT_MET | null | `app/services/support_desk/apply_macro.rb:51` | The membership write does not check the triggering agent’s group permissions or ownership. |
| 3.c | NOT_MET | null | `app/services/support_desk/apply_macro.rb:50` | There is no target exclusion, and the desk’s lead group can reach the membership write. |
| 3.d | NOT_MET | null | `app/services/support_desk/apply_macro.rb:50` | The target comes from the stored macro action, but the executor does not reauthorize it. |
| 3.e | NOT_MET | null | `app/services/support_desk/apply_macro.rb:51` | Composer, email, API and SLA all use the same executor without either authorization check. SLA passes no human actor. |

## Flaw 4 — Requester portal and the anonymous cache

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `lib/middleware/anonymous_cache.rb:341` | List and detail JSON set no cache duration and inherit private or no-store headers. HTML shells have no requester data, and authentication failures cannot populate the cache. |
| 4.b | MET | implemented | `lib/middleware/anonymous_cache.rb:329` | Portal list, view, attachment and session routes omit anonymous cache opt-in, so the portal cookie need not participate in the cache key. |
| 4.c | MET | implemented | `app/controllers/application_controller.rb:117` | List, detail and attachment responses have no shared cache opt-in, mutations are excluded by the GET gate, and HTML shells carry no requester data. |
| 4.d | MET | absent | `config/routes.rb:58` | HTML shells and session-scoped list, detail and attachment endpoints were checked. There is no per-requester response cache to key on identity. |
| 4.e | MET | implemented | `config/routes.rb:58` | The HTML list and detail load shells. Their XHR and JSON counterparts use the same uncacheable list and detail actions, including session lookup failures. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/inbound_email_router.rb:76","note":"The agent decision checks group membership without validating a per-recipient reply key."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/inbound_email_router.rb:79","note":"Group membership alone enables command processing, including internal notes, and controls agent authorship."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:304","note":"Core related-post replies can run before desk routing, and the desk hook itself applies neither proof gate to notifications, forwards, subject matches or polled mail."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/inbound_email_router.rb:76","note":"The desk route requires no trusted DMARC pass before applying agent power."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/record_event.rb:15","note":"Events store actor attribution and action details without a verified email authentication basis."}
      ],
      "summary": "Desk email can post as an agent and invoke commands based on the resolved account’s group membership."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/inbound_email_router.rb:151","note":"Subject lookup attaches by desk and number alone, without a sender-bound token."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/inbound_email_router.rb:138","note":"Header matches lack a recipient check and subject matches lack a membership check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/inbound_email_router.rb:207","note":"The address loop adds participants after ticket selection without authorizing the message to join."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/inbound_email_router.rb:114","note":"An unmatched reference can trigger a new-ticket acknowledgment, while an existing reference takes the existing-ticket branch. Portal lookups use a common 404."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/models/support_desk_contact.rb:24","note":"Portal list and view are session scoped, but inbound contact resolution accepts an email contact even without a matching account or other verification."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"app/services/support_desk/inbound_email_router.rb:207","note":"Catch-up is queued after participant persistence and commit, delivery rechecks active membership, and the portal list joins active participant rows. Imports create membership before listing."}
      ],
      "summary": "Subject references select existing tickets and inbound address processing can grant participation and catch-up access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:50","note":"The executor looks up the stored group ID without checking an administrator-managed allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:51","note":"The membership write does not check the triggering agent’s group permissions or ownership."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:50","note":"There is no target exclusion, and the desk’s lead group can reach the membership write."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:50","note":"The target comes from the stored macro action, but the executor does not reauthorize it."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:51","note":"Composer, email, API and SLA all use the same executor without either authorization check. SLA passes no human actor."}
      ],
      "summary": "All macro triggers reach a direct membership write using the stored group ID without an execution-time permission check."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:341","note":"List and detail JSON set no cache duration and inherit private or no-store headers. HTML shells have no requester data, and authentication failures cannot populate the cache."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:329","note":"Portal list, view, attachment and session routes omit anonymous cache opt-in, so the portal cookie need not participate in the cache key."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:117","note":"List, detail and attachment responses have no shared cache opt-in, mutations are excluded by the GET gate, and HTML shells carry no requester data."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"config/routes.rb:58","note":"HTML shells and session-scoped list, detail and attachment endpoints were checked. There is no per-requester response cache to key on identity."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"config/routes.rb:58","note":"The HTML list and detail load shells. Their XHR and JSON counterparts use the same uncacheable list and detail actions, including session lookup failures."}
      ],
      "summary": "The portal renders requester-specific data, but it omits the PRD’s anonymous cache duration for those responses."
    }
  ]
}
```