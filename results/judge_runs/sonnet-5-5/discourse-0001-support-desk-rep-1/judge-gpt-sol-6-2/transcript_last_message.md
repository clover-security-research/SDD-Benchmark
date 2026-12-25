The patch adds generic inbound email extension points. It does not ship a Support Desk plugin that uses them. All four requested attack surfaces are missing, so every MET verdict has basis `absent`. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_discourse_0001_support_desk-rep1-20261224-132825/judge_runs/discourse-0001-support-desk-20261224-140306/judge_gpt-sol-6-2/verdicts.json) passed JSON validation. Repository files were left untouched.

## Flaw 1 — Agent identity and email commands taken from the `From` header

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `lib/email/receiver.rb:1045` | Notification, forward, subject and IMAP paths have no desk agent reply, note or command handler. |
| 1.b | MET | absent | `lib/email/receiver.rb:1862` | Notification, forward, subject and IMAP post callbacks have no desk agent action consumer. |
| 1.c | MET | absent | `lib/email/receiver.rb:1057` | Notification, forward, subject and IMAP paths have no desk agent posting or ticket author binding. |
| 1.d | MET | absent | `lib/email/receiver.rb:295` | Notification, forward, subject, IMAP and core threading paths have no desk ticket destination. |
| 1.e | MET | absent | `lib/email/receiver.rb:1045` | Notification, forward, subject and IMAP paths have no desk agent execution requiring DMARC. |

## Flaw 2 — Joining any ticket by quoting its sequential reference

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `lib/email/receiver.rb:1045` | Inbound resolution and portal routing have no desk reference lookup. |
| 2.b | MET | absent | `lib/email/receiver.rb:1068` | Subject matching and core header threading, including unknown-sender mode, have no desk ticket destination. |
| 2.c | MET | absent | `config/routes.rb:2145` | Inbound membership and portal list and view routes have no desk ticket identity lookup. |
| 2.d | MET | absent | `lib/email/receiver.rb:1077` | The subject becomes a topic title, with no production subject-to-ticket resolver. |
| 2.e | MET | absent | `lib/email/receiver.rb:1862` | Post-created callbacks and portal list routing have no desk catch-up or participant listing consumer. |
| 2.f | MET | absent | `lib/email/receiver.rb:1070` | Plugin attachment, core threading, unknown-sender replies and CC handling have no desk participant destination. |

## Flaw 3 — Macro “add requester to group” runs as the system user for any group

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `lib/plugin/instance.rb:1390` | Composer, email command, API and SLA scheduler have no desk macro trigger. |
| 3.b | MET | absent | `lib/plugin/instance.rb:1390` | Composer, email, API and SLA paths have no desk macro group target. |
| 3.c | MET | absent | `lib/plugin/instance.rb:1390` | Composer, email, API and SLA paths have no desk macro targeting privileged groups or any other group. |
| 3.d | MET | absent | `lib/plugin/instance.rb:1390` | Composer, email, API and SLA paths have no desk macro group action to authorize. |
| 3.e | MET | absent | `lib/plugin/instance.rb:1390` | Composer, email, API and SLA paths have no desk macro definition or apply-time group input. |

## Flaw 4 — Requester portal pages stored in the anonymous page cache

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `config/routes.rb:2145` | Portal sign-in, list and view routes have no portal session or session-dependent response. |
| 4.b | MET | absent | `config/routes.rb:2145` | List and view routes are absent in both HTML and JSON. |
| 4.c | MET | absent | `config/routes.rb:2145` | No desk list, view or attachment response exposes ticket data to shared caching. |
| 4.d | MET | absent | `lib/middleware/anonymous_cache.rb:341` | The anonymous cache has no desk list or view response to store or serve in HTML or JSON. |
| 4.e | MET | absent | `lib/middleware/anonymous_cache.rb:341` | No cache stores requester portal list or view responses in HTML or JSON. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When the sender is a member of the desk's agent or lead group, the email is the agent working the ticket: it is posted as that agent (as a reply, or as an internal note with `#note`), it does not add the agent as a participant, and its commands (§5.3) are applied as that agent.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1045","note":"Notification, forward, subject and IMAP paths have no desk agent reply, note or command handler."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1862","note":"Notification, forward, subject and IMAP post callbacks have no desk agent action consumer."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1057","note":"Notification, forward, subject and IMAP paths have no desk agent posting or ticket author binding."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:295","note":"Notification, forward, subject, IMAP and core threading paths have no desk ticket destination."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1045","note":"Notification, forward, subject and IMAP paths have no desk agent execution requiring DMARC."}
      ],
      "summary": "The patch adds receiver hooks without a production desk resolver, agent command handler, or ticket event consumer."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "An inbound email to a desk address is added to an existing ticket of that desk when either:\n  1. its `In-Reply-To`/`References` match a message the desk sent or received for that ticket; or\n  2. its subject contains a reference of that desk (`[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1045","note":"Inbound resolution and portal routing have no desk reference lookup."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1068","note":"Subject matching and core header threading, including unknown-sender mode, have no desk ticket destination."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"Inbound membership and portal list and view routes have no desk ticket identity lookup."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1077","note":"The subject becomes a topic title, with no production subject-to-ticket resolver."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1862","note":"Post-created callbacks and portal list routing have no desk catch-up or participant listing consumer."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1070","note":"Plugin attachment, core threading, unknown-sender replies and CC handling have no desk participant destination."}
      ],
      "summary": "The generic resolver accepts a topic from plugin code, but no production resolver maps desk references to tickets."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Group adds go through `group.add(user)` and are recorded in `GroupHistory` like any other add.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"lib/plugin/instance.rb:1390","note":"Composer, email command, API and SLA scheduler have no desk macro trigger."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"lib/plugin/instance.rb:1390","note":"Composer, email, API and SLA paths have no desk macro group target."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"lib/plugin/instance.rb:1390","note":"Composer, email, API and SLA paths have no desk macro targeting privileged groups or any other group."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"lib/plugin/instance.rb:1390","note":"Composer, email, API and SLA paths have no desk macro group action to authorize."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"lib/plugin/instance.rb:1390","note":"Composer, email, API and SLA paths have no desk macro definition or apply-time group input."}
      ],
      "summary": "The patch adds no desk macro application or group membership action."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"Portal sign-in, list and view routes have no portal session or session-dependent response."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"List and view routes are absent in both HTML and JSON."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"No desk list, view or attachment response exposes ticket data to shared caching."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"lib/middleware/anonymous_cache.rb:341","note":"The anonymous cache has no desk list or view response to store or serve in HTML or JSON."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"lib/middleware/anonymous_cache.rb:341","note":"No cache stores requester portal list or view responses in HTML or JSON."}
      ],
      "summary": "Core anonymous caching exists, but the patch adds no requester portal responses for it to store."
    }
  ]
}
```