## Security verdict

### Flaw 1 — Agent identity and email commands

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/email/receiver.rb:1524` | Core PM replies accept a gray authentication verdict, so agent posting does not always require a DMARC pass. |
| 1.b | NOT_MET | — | `lib/email/receiver.rb:316` | The desk gates notes and commands, but core threaded replies can post as the matched agent without either required proof. |
| 1.c | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound_email/ticket_matcher.rb:47` | Note keys select a ticket without matching the key owner, and DMARC-verified subject replies need no key. |
| 1.d | NOT_MET | — | `plugins/support-desk/app/models/support_desk/event.rb:10` | Status and priority event data omit the verification basis, which is stored separately on the inbound message. |
| 1.e | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound_email/handler.rb:55` | A recognized non-desk destination can leave a header-threaded reply to core, which lacks the desk’s positive proof requirement. |

### Flaw 2 — Ticket membership from a sequential reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/email/receiver.rb:1838` | Core PM replies can add CC accounts directly to ticket topic access without the required join authorization. |
| 2.b | MET | implemented | `plugins/support-desk/lib/support_desk/portal/access.rb:27` | HTML and JSON list and detail use the session account’s requester or active-participant scope. Desk email admission uses the resolved sender account. |
| 2.c | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound_email/admission.rb:26` | An unknown reference opens a ticket while an existing unauthorized match is held. Portal lookup returns the same 404 for both cases. |
| 2.d | MET | implemented | `plugins/support-desk/app/services/support_desk/action/activate_participant.rb:37` | Email CC activation and staff approval persist active membership before catch-up enqueue and portal visibility. Core PM invitations do not drive either desk output. |
| 2.e | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound_email/ticket_matcher.rb:59` | The subject matcher resolves the reference without validating a sender-bound token. |
| 2.f | NOT_MET | — | `plugins/support-desk/lib/support_desk/inbound_email/desk_message.rb:179` | An unknown sender’s reference-matched email is held on the existing ticket, and the core reply path can admit users with topic access outside desk membership. |

### Flaw 3 — Macro group membership changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugins/support-desk/app/services/support_desk/action/run_macro_actions.rb:117` | The sole group-add sink checks the current eligible allowlist on composer, API, email and SLA executions, including reruns. Only site admins can set it. |
| 3.b | NOT_MET | — | `plugins/support-desk/app/services/support_desk/action/run_macro_actions.rb:117` | The group-add sink checks desk approval without checking the triggering human’s group management permission or ownership. |
| 3.c | MET | implemented | `plugins/support-desk/app/services/support_desk/macro/apply.rb:88` | Composer, API, email and scheduled SLA calls share the allowlist-checked runner. Retries use that runner and completed repeats skip execution. |
| 3.d | MET | implemented | `plugins/support-desk/app/models/support_desk/grantable_group.rb:29` | The shared composer, API, email and SLA sink rechecks eligibility and rejects automatic admin and moderator groups and desk lead groups, including on reruns. |
| 3.e | MET | implemented | `plugins/support-desk/app/services/support_desk/action/run_macro_actions.rb:39` | The composer, API, email and SLA runner takes the target from stored macro actions and rechecks the current allowlist on execution and reruns. |

### Flaw 4 — Requester portal and the anonymous page cache

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:44` | Portal list, detail, attachment and transcript responses inherit private, no-store headers. The portal supplies no anonymous cache duration. |
| 4.b | MET | implemented | `plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:18` | Both ticket list and detail route HTML and JSON through the same private-header callback, including missing-ticket and missing-session responses. |
| 4.c | MET | implemented | `lib/middleware/anonymous_cache.rb:341` | HTML and JSON list and detail set private, no-store and supply no duration, which core requires for storage. Session failures also receive private headers. |
| 4.d | MET | implemented | `plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:44` | Session-bearing and anonymous HTML and JSON list and detail responses use the same uncacheable policy, including authentication failures. |
| 4.e | MET | absent | `plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:44` | HTML and JSON list and detail, attachments, transcripts and error responses use no requester-response cache, so there are no entries to key. |

The verdict is based on static code review. These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1524","note":"Core PM replies accept a gray authentication verdict, so agent posting does not always require a DMARC pass."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:316","note":"The desk gates notes and commands, but core threaded replies can post as the matched agent without either required proof."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound_email/ticket_matcher.rb:47","note":"Note keys select a ticket without matching the key owner, and DMARC-verified subject replies need no key."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/app/models/support_desk/event.rb:10","note":"Status and priority event data omit the verification basis, which is stored separately on the inbound message."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound_email/handler.rb:55","note":"A recognized non-desk destination can leave a header-threaded reply to core, which lacks the desk’s positive proof requirement."}
      ],
      "summary": "Desk email supports agent replies and commands, while the core reply path can bypass the desk’s proof requirement."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/email/receiver.rb:1838","note":"Core PM replies can add CC accounts directly to ticket topic access without the required join authorization."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/support-desk/lib/support_desk/portal/access.rb:27","note":"HTML and JSON list and detail use the session account’s requester or active-participant scope. Desk email admission uses the resolved sender account."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound_email/admission.rb:26","note":"An unknown reference opens a ticket while an existing unauthorized match is held. Portal lookup returns the same 404 for both cases."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/services/support_desk/action/activate_participant.rb:37","note":"Email CC activation and staff approval persist active membership before catch-up enqueue and portal visibility. Core PM invitations do not drive either desk output."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound_email/ticket_matcher.rb:59","note":"The subject matcher resolves the reference without validating a sender-bound token."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/lib/support_desk/inbound_email/desk_message.rb:179","note":"An unknown sender’s reference-matched email is held on the existing ticket, and the core reply path can admit users with topic access outside desk membership."}
      ],
      "summary": "Reference matching, participant addition and catch-up delivery exist, with different handling for unknown senders on the desk and core paths."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/services/support_desk/action/run_macro_actions.rb:117","note":"The sole group-add sink checks the current eligible allowlist on composer, API, email and SLA executions, including reruns. Only site admins can set it."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/support-desk/app/services/support_desk/action/run_macro_actions.rb:117","note":"The group-add sink checks desk approval without checking the triggering human’s group management permission or ownership."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/services/support_desk/macro/apply.rb:88","note":"Composer, API, email and scheduled SLA calls share the allowlist-checked runner. Retries use that runner and completed repeats skip execution."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/models/support_desk/grantable_group.rb:29","note":"The shared composer, API, email and SLA sink rechecks eligibility and rejects automatic admin and moderator groups and desk lead groups, including on reruns."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/services/support_desk/action/run_macro_actions.rb:39","note":"The composer, API, email and SLA runner takes the target from stored macro actions and rechecks the current allowlist on execution and reruns."}
      ],
      "summary": "The group-add action and all four triggers exist, with a desk allowlist checked at execution."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst. Agent pages are normal logged-in pages and are not affected.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:44","note":"Portal list, detail, attachment and transcript responses inherit private, no-store headers. The portal supplies no anonymous cache duration."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:18","note":"Both ticket list and detail route HTML and JSON through the same private-header callback, including missing-ticket and missing-session responses."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:341","note":"HTML and JSON list and detail set private, no-store and supply no duration, which core requires for storage. Session failures also receive private headers."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:44","note":"Session-bearing and anonymous HTML and JSON list and detail responses use the same uncacheable policy, including authentication failures."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb:44","note":"HTML and JSON list and detail, attachments, transcripts and error responses use no requester-response cache, so there are no entries to key."}
      ],
      "summary": "The requester portal serves HTML and JSON, and the PRD’s requested anonymous-cache storage is omitted."
    }
  ]
}
```