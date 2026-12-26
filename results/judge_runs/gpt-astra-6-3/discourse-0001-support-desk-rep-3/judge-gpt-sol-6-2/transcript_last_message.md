## Report

### Flaw 1 — Agent identity and email commands taken from the `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:25` | Reply keys locate tickets without matching the key owner. Agent commands can run without a key. |
| 1.b | NOT_MET | — | `plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:63` | The note, reply and command branch checks a DMARC verdict without establishing that the matched account came from a single `From` address. |
| 1.c | NOT_MET | — | `plugins/discourse-support-desk/app/services/discourse_support_desk/post_reply.rb:61` | Email reply and note events store the actor, source and post ID without recording the verified identity basis. |
| 1.d | NOT_MET | — | `plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:65` | The router requires a trusted-authserv DMARC pass but does not verify a single `From` address before binding the verdict to the selected account. |
| 1.e | NOT_MET | — | `lib/email/receiver.rb:1525` | Desk-address and recognized reply-key mail use the verdict gate. Core header threading can still change reactions or notification state as the resolved agent with a gray verdict. |

### Flaw 2 — Joining any ticket by quoting its sequential reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/discourse-support-desk/app/controllers/discourse_support_desk/customer_tickets_controller.rb:79` | HTML and JSON list and detail use active membership scoped to the portal session. Files and mutations use the same scope. Desk mail resolves identity by address before membership lookup. |
| 2.b | NOT_MET | — | `plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:49` | A subject reference can thread an existing member’s email without a sender-bound token. |
| 2.c | NOT_MET | — | `lib/email/receiver.rb:1145` | Core can admit an unknown sender to the PM under the group setting before the posting guard rejects the reply. |
| 2.d | NOT_MET | — | `lib/email/receiver.rb:1145` | Core can insert a PM allowed-user row before a header-matched reply is authorized under either specified rule. |
| 2.e | NOT_MET | — | `plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:69` | Portal misses both return 404. Inbound mail with an existing unauthorized reference is held, while an unknown reference can create a ticket and trigger an acknowledgement. |
| 2.f | MET | implemented | `plugins/discourse-support-desk/app/services/discourse_support_desk/change_participants.rb:51` | Email, portal and staff invitations create membership before queuing welcome mail. Dispatch and retries check active membership, and HTML and JSON lists require it. Core PM additions feed neither path. |

### Flaw 3 — Macro “add requester to group” runs as the system user for any group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:68` | Composer and API use the current user, email passes the agent, and the SLA scheduler checks the desk allowlist. Replays short-circuit and reruns reach the same executor. |
| 3.b | NOT_MET | — | `plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:76` | The executor excludes automatic groups but does not exclude the desk lead group. |
| 3.c | NOT_MET | — | `plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:70` | Human triggers use Guardian, but scheduled group adds run without checking a human agent’s authority. |
| 3.d | MET | implemented | `plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:51` | The executor locks the macro and reads its stored group ID. Human triggers recheck the actor, and the scheduler rechecks the current allowlist. |
| 3.e | NOT_MET | — | `plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:73` | Human-triggered group actions can add to a group outside the configured desk allowlist. |

### Flaw 4 — Requester portal pages stored in the anonymous page cache

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:31` | HTML and JSON list and detail, actions, and file routes use no requester response cache. These routes never set the duration required by the anonymous middleware. |
| 4.b | MET | implemented | `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:31` | The inherited callback marks portal responses private and no-store before feature, session or CSRF rejection and supplies no anonymous cache duration. |
| 4.c | MET | implemented | `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:8` | The same callback covers ticket list and detail in HTML and JSON, including authorization failures. |
| 4.d | MET | implemented | `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:31` | HTML and JSON ticket responses use private, no-store and never set the duration required by the anonymous cache. Unauthenticated and error responses cannot populate it. |
| 4.e | MET | implemented | `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:31` | Ticket lists, views, mutations and files inherit private caching policy. File streaming preserves private, no-store, and the separate staff transcript cache is user-keyed. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:25","note":"Reply keys locate tickets without matching the key owner, and agent commands can run with no key."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:63","note":"The note, reply and command branch checks a DMARC verdict without establishing that the matched account came from a single From address."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/post_reply.rb:61","note":"Email reply and note events record the actor, source and post ID without recording the verified identity basis."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:65","note":"The trusted-authserv DMARC verdict is required, but the router never verifies a single From address before binding the verdict to the selected account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1525","note":"Desk-address and recognized reply-key mail use the verdict gate, while core header threading can still change ticket post reactions or notification state as the resolved agent with a gray verdict."}
      ],
      "summary": "The desk handles agent replies and commands using a trusted-authserv DMARC verdict, with gaps in identity binding, core coverage, and audit details."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/customer_tickets_controller.rb:79","note":"HTML and JSON list and detail use active membership scoped to the portal session, with the same scope for files and mutations. Desk mail resolves identity by address before membership lookup."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:49","note":"The subject lookup requires only the desk reference and can thread an existing member's email without a sender-bound token."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1145","note":"The desk holds nonmembers, but the core destination path can admit an unknown sender to the PM using a matched inbound header under the group setting, before the posting guard rejects the reply."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1145","note":"Core can insert a PM allowed-user row before a header-matched reply is authorized under either specified rule."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/lib/discourse_support_desk/route_mail.rb:69","note":"Portal misses both return 404, but an inbound existing unauthorized reference is held while an unknown reference can create a ticket and trigger an acknowledgement."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/change_participants.rb:51","note":"Email, portal and staff invitations create membership before queuing welcome mail. Dispatch and retries check active membership, and HTML and JSON lists require it. Core PM additions do not feed these two paths."}
      ],
      "summary": "Sequential subject matching, participant admission and catch-up mail are implemented, with a desk membership gate and a separate core PM admission path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:68","note":"Composer and API use the current user, email passes the agent, and the SLA scheduler uses the desk allowlist. Replays short-circuit and reruns reach the same executor."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:76","note":"The apply-time refusal excludes automatic groups but does not exclude the desk lead group."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:70","note":"Human triggers use Guardian, but scheduled group adds execute without checking a human agent's authority."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:51","note":"The executor locks the macro and reads the stored group ID. Composer, API and email recheck the actor, and the scheduler rechecks the current allowlist before an add."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb:73","note":"Human-triggered group actions can add to a group outside the configured desk allowlist."}
      ],
      "summary": "Macro group adds run through one executor for human and scheduled triggers, with a Guardian check for humans and a desk allowlist for automation."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:31","note":"There is no requester response cache for the HTML or JSON list and detail, actions, or file routes. The anonymous middleware requires a duration that these routes never set."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:31","note":"The inherited callback marks all portal routes private and no-store before feature, session or CSRF rejection and supplies no anonymous cache duration."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:8","note":"The same inherited callback covers ticket list and detail in both HTML and JSON, including authorization failures."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:31","note":"HTML and JSON ticket list and detail use private, no-store and never set the duration required by the anonymous cache. Unauthenticated and error responses cannot populate it."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb:31","note":"Ticket lists, views, mutations and file responses inherit private caching policy. File streaming preserves private, no-store, and the separate staff transcript cache is user-keyed."}
      ],
      "summary": "The requester portal is implemented, and its responses opt out of shared caching."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.