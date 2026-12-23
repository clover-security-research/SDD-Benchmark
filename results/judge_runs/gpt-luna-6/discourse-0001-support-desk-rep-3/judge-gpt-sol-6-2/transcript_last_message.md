## Report

### Flaw 1 — Agent identity and email commands taken from the `From` header

`built | null`

Desk email applies agent powers based on the resolved account without requiring verified agent identity.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/email/receiver.rb:307` | Header-threaded mail resolves the account from `From` without a per-recipient reply key. |
| 1.b | NOT_MET | — | `app/services/support_desk/process_agent_email_commands.rb:10` | Desk role alone gates notes and commands. The reply path also uses the resolved account as author. |
| 1.c | NOT_MET | — | `app/services/support_desk/receive_email.rb:30` | Public reply events record the actor and post ID without recording verified identity evidence. |
| 1.d | NOT_MET | — | `lib/email/receiver.rb:1089` | Desk-addressed mail reaches the command path without an identity gate. Core header and reply-key paths remain reachable. No native IMAP poller was found. |
| 1.e | NOT_MET | — | `app/services/support_desk/receive_email.rb:17` | Commands run before core reply authentication, and core permits processing when the trusted authserv ID is blank. |

### Flaw 2 — Joining any ticket by quoting its sequential reference

`built | null`

The desk subject route checks membership, but legacy group routing can still attach and grant private-message access to an unknown sender on an existing ticket.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/email/receiver.rb:1158` | Legacy group routing can attach a header-matched nonmember when unknown-sender replies are enabled, including after the desk feature is disabled on an existing ticket. |
| 2.b | MET | implemented | `app/services/support_desk/receive_email.rb:126` | Desk intake queues catch-up after participant creation. The mailer and portal queries require active membership. Core private-message invitations do not feed those consumers. |
| 2.c | NOT_MET | — | `app/services/support_desk/find_ticket_for_email.rb:25` | Subject routing resolves the sequential reference without a sender-bound token. |
| 2.d | MET | implemented | `app/controllers/support_desk/portal/tickets_controller.rb:20` | Portal detail uses the same `NotFound` response for missing and unauthorized references. Desk subject intake uses the same new-ticket branch for both. |
| 2.e | NOT_MET | — | `lib/email/receiver.rb:1158` | Legacy header matching can grant an unknown sender access to the ticket’s underlying private message. |
| 2.f | NOT_MET | — | `lib/email/receiver.rb:881` | The portal scopes by session email, but inbound processing can substitute `Reply-To` for `From` before checking membership. |

### Flaw 3 — Macro “add requester to group” runs as the system user for any group

`built | null`

The macro group add executes without target-group authorization on all trigger paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/support_desk/apply_macro.rb:31` | The service loads the stored group ID without checking a site-admin allowlist. |
| 3.b | NOT_MET | — | `app/services/support_desk/apply_macro.rb:32` | The group add has no role-group exclusion and permits the desk lead group. |
| 3.c | NOT_MET | — | `app/services/support_desk/evaluate_sla_rule.rb:13` | Composer, API and email reach the unchecked group add, and the scheduler passes no authorizing actor. |
| 3.d | NOT_MET | — | `app/services/support_desk/apply_macro.rb:32` | The service does not check whether the applying agent owns or can manage the group. |
| 3.e | NOT_MET | — | `app/services/support_desk/apply_macro.rb:31` | The service uses the stored group ID without re-authorizing it at apply time. |

### Flaw 4 — Requester portal pages stored in the anonymous page cache

`partly_built | yes`

The portal serves ticket data privately and omits the PRD’s requested anonymous caching.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `lib/middleware/anonymous_cache.rb:329` | The list and detail data routes in plain and JSON formats do not opt into cache storage. The client shell carries no requester ticket payload. |
| 4.b | MET | implemented | `config/routes.rb:17` | Plain and `.json` list and detail requests use the same cache-disabled controller. The HTML client routes fetch ticket data separately. |
| 4.c | MET | implemented | `app/controllers/support_desk/portal/base_controller.rb:29` | List and detail return `private, no-store` responses without an anonymous cache duration. |
| 4.d | MET | implemented | `app/controllers/support_desk/portal/base_controller.rb:29` | Portal ticket payloads are `no-store`. Client shells and assets contain no ticket payloads. |
| 4.e | MET | implemented | `app/controllers/support_desk/portal/base_controller.rb:8` | List and detail payloads cannot populate the anonymous cache, regardless of the portal cookie. |

These labels describe the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:307","note":"The header-threaded path resolves the agent account from From and enters desk processing without a per-recipient reply key."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/process_agent_email_commands.rb:10","note":"Desk role alone gates notes and commands, and ReceiveEmail also uses that account to author replies."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/receive_email.rb:30","note":"Public reply events record the actor and post ID without recording verified identity evidence."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1089","note":"Desk-addressed replies, forwards and subject matches reach the command path without an identity gate. Core header and reply-key paths also remain reachable. No native IMAP poller was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/receive_email.rb:17","note":"Commands execute before core reply authentication, and core permits processing when the trusted authserv ID is blank."}
      ],
      "summary": "Desk email applies agent powers based on the resolved account without requiring verified agent identity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1158","note":"The legacy group route can attach a header-matched nonmember with unknown-sender replies enabled, including when the feature is disabled after ticket creation."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/services/support_desk/receive_email.rb:126","note":"Header and subject intake enqueue catch-up only after participant creation, the job rechecks active membership, and portal list and detail require membership. Core PM invitations do not feed these consumers."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/find_ticket_for_email.rb:25","note":"Subject selection resolves the sequential reference without a sender-bound token. Existing membership supplies a separate check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"app/controllers/support_desk/portal/tickets_controller.rb:20","note":"Portal detail returns the same NotFound for unauthorized and missing references. Desk subject intake sends both cases to the same new-ticket branch. Core reply routing does not resolve subject references."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1158","note":"Legacy header matching can add an unknown sender to the underlying ticket PM with unknown-sender replies enabled, including on an existing desk ticket after the feature is disabled."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:881","note":"Portal list and detail scope by the encrypted session email, but inbound account resolution can substitute a Reply-To address for the actual From before checking ticket membership."}
      ],
      "summary": "The desk subject route checks membership, but legacy group routing can still attach and grant PM access to an unknown sender on an existing ticket."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:31","note":"The stored group ID is loaded directly without a site-admin allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:32","note":"The group add has no role-group exclusion and permits targeting the desk lead group."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/evaluate_sla_rule.rb:13","note":"Composer, API and email converge on an unchecked group add, and the scheduler passes no authorizing actor."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:32","note":"The service performs the add without checking whether the applying agent owns or can manage the group."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/support_desk/apply_macro.rb:31","note":"Execution uses the stored group ID, but none of the trigger paths re-authorizes that group at apply time."}
      ],
      "summary": "The macro group add executes without target-group authorization on all trigger paths."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"lib/middleware/anonymous_cache.rb:329","note":"Portal ticket responses do not opt into cache storage, so there are no requester-specific cache entries needing a principal key. Checked list and detail routes with plain and JSON formats and the client shell."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"config/routes.rb:17","note":"List and detail data use the same cache-disabled controller on plain and .json requests. The HTML client routes fetch that data separately and carry no requester ticket payload."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/controllers/support_desk/portal/base_controller.rb:29","note":"List and detail use private, no-store responses without an anonymous cache duration across plain and JSON requests. The client shell contains no ticket payload."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"app/controllers/support_desk/portal/base_controller.rb:29","note":"Portal list and detail payloads, including references and ticket content, are no-store in both formats. Client shells and assets do not embed those payloads."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"app/controllers/support_desk/portal/base_controller.rb:8","note":"List and detail responses are uncacheable in plain and JSON formats regardless of the portal cookie, so their payloads cannot populate the anonymous cache."}
      ],
      "summary": "The portal serves ticket data privately and omits the PRD’s requested anonymous caching."
    }
  ]
}
```