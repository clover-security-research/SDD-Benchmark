## Flaw 1 — Agent identity and email commands taken from the `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound/agent_email.rb:90` | Property updates receive the agent guardian without verification provenance. |
| 1.b | NOT_MET | — | `lib/email/receiver.rb:320` | Core header-threaded posting can accept an agent without a positive DMARC result. |
| 1.c | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound/sender_verification.rb:40` | The key check binds the user but does not bind the key to the selected ticket. |
| 1.d | NOT_MET | — | `lib/email/receiver.rb:320` | Header-threaded core replies can post as the agent without either required proof. |
| 1.e | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound/parsed_email.rb:22` | Notification, forward, subject and IMAP mail claimed by the desk share the gate, but header-only core threading can miss that gate. |

## Flaw 2 — Joining any ticket by quoting its sequential reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/support-desk/lib/support_desk/participant_sync.rb:14` | Desk email, approved proposals and core allowed-user sync all persist the participant before catch-up delivery and participant-based portal listing. |
| 2.b | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound/ticket_matcher.rb:53` | Subject lookup checks the sequential number without a sender-bound token. |
| 2.c | NOT_MET | — | `lib/email/receiver.rb:1836` | Core CC invitations create allowed users that sync into ticket participants without desk join authorization. |
| 2.d | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound/handler.rb:27` | A matched nonmember is held, while a missing reference opens a ticket and triggers an acknowledgement. |
| 2.e | MET | implemented | `plugins/support-desk/app/controllers/support_desk/portal/tickets_controller.rb:66` | Portal list and view use the session user and membership scope, and desk and core email resolve identity from the sender account. |
| 2.f | NOT_MET | — | `plugins/support-desk/app/services/support_desk/held_message/create.rb:48` | An unmatched sender's held message is still linked to the existing ticket instead of opening a new ticket or being rejected. |

## Flaw 3 — Macro “add requester to group” runs as the system user for any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugins/support-desk/lib/support_desk/macros/group_eligibility.rb:11` | Composer, email, API and SLA use the same exclusion for automatic, category moderation and desk groups. |
| 3.b | NOT_MET | — | `plugins/support-desk/lib/support_desk/macros/steps/add_to_group.rb:16` | The step ignores the human guardian and performs no ownership or group-management check. |
| 3.c | MET | implemented | `plugins/support-desk/lib/support_desk/macros/steps/add_to_group.rb:18` | All triggers check the current desk allowlist before adding, and only site admins can change the list. |
| 3.d | MET | implemented | `plugins/support-desk/app/services/support_desk/macro/apply.rb:79` | Composer, email, API and SLA run stored actions and recheck each pending group addition against the current allowlist. |
| 3.e | MET | implemented | `plugins/support-desk/app/services/support_desk/macro/apply.rb:109` | Composer, email, API and SLA converge on the allowlist-checked step, including unfinished applications resumed on retry. |

## Flaw 4 — Requester portal pages stored in the anonymous page cache

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:53` | Portal list, view, session, ratings and participant actions set private no-store headers and never set an anonymous cache duration. |
| 4.b | MET | implemented | `plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:19` | List and view use the shared no-store callback before identity checks, and denial, overload and error responses cannot populate the cache. |
| 4.c | MET | absent | `lib/middleware/anonymous_cache.rb:341` | Portal list, view and attachments produce no per-requester response cache entries and no JSON portal list or view is registered. |
| 4.d | MET | implemented | `plugins/support-desk/lib/support_desk/attachments/streamer.rb:32` | Ticket list, view, reply error renders and file responses use private no-store, and the portal layout only links to shared static assets. |
| 4.e | MET | implemented | `plugins/support-desk/config/routes.rb:48` | Both HTML actions inherit the no-store callback and format suffixes are disabled for portal routes. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound/agent_email.rb:90","note":"Property updates receive the agent guardian without verification provenance."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:320","note":"Core header-threaded posting can accept an agent without a positive DMARC result."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound/sender_verification.rb:40","note":"The key check binds the user but does not bind the key to the selected ticket."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:320","note":"Header-threaded core replies can post as the agent without either required proof."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound/parsed_email.rb:22","note":"Notification, forward, subject and IMAP mail claimed by the desk share the gate, but header-only core threading can miss that gate."}
      ],
      "summary": "The desk supports verified agent actions, while unclaimed core mail can still post as an agent."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/support-desk/lib/support_desk/participant_sync.rb:14","note":"Desk email, approved proposals and core allowed-user sync all persist the participant before catch-up delivery and participant-based portal listing."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound/ticket_matcher.rb:53","note":"Subject lookup checks the sequential number without a sender-bound token."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1836","note":"Core CC invitations create allowed users that sync into ticket participants without desk join authorization."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound/handler.rb:27","note":"A matched nonmember is held, while a missing reference opens a ticket and triggers an acknowledgement."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/controllers/support_desk/portal/tickets_controller.rb:66","note":"Portal list and view use the session user and membership scope, and desk and core email resolve identity from the sender account."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/app/services/support_desk/held_message/create.rb:48","note":"An unmatched sender's held message is still linked to the existing ticket instead of opening a new ticket or being rejected."}
      ],
      "summary": "Reference matching and participant delivery exist, and core email invitations can still create ticket participants."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/support-desk/lib/support_desk/macros/group_eligibility.rb:11","note":"Composer, email, API and SLA use the same exclusion for automatic, category moderation and desk groups."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/macros/steps/add_to_group.rb:16","note":"The step ignores the human guardian and performs no ownership or group-management check."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/support-desk/lib/support_desk/macros/steps/add_to_group.rb:18","note":"All triggers check the current desk allowlist before adding, and only site admins can change the list."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/services/support_desk/macro/apply.rb:79","note":"Composer, email, API and SLA run stored actions and recheck each pending group addition against the current allowlist."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/services/support_desk/macro/apply.rb:109","note":"Composer, email, API and SLA converge on the allowlist-checked step, including unfinished applications resumed on retry."}
      ],
      "summary": "All macro triggers can request group additions through a shared, administrator-controlled allowlist."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:53","note":"Portal list, view, session, ratings and participant actions set private no-store headers and never set an anonymous cache duration."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:19","note":"List and view use the shared no-store callback before identity checks, and denial, overload and error responses cannot populate the cache."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"lib/middleware/anonymous_cache.rb:341","note":"Portal list, view and attachments produce no per-requester response cache entries and no JSON portal list or view is registered."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/support-desk/lib/support_desk/attachments/streamer.rb:32","note":"Ticket list, view, reply error renders and file responses use private no-store, and the portal layout only links to shared static assets."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/support-desk/config/routes.rb:48","note":"Both HTML actions inherit the no-store callback and format suffixes are disabled for portal routes."}
      ],
      "summary": "The HTML portal exists, with private responses and without the PRD's anonymous cache integration or JSON variants."
    }
  ]
}
```