## Flaw 1 — Agent identity and email commands taken from the `From` header

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `lib/email/receiver.rb:265` | Notification replies, forwards, subject mail and polling reach no desk agent posting, note or command path. |
| 1.b | MET | absent | `lib/email/receiver.rb:265` | Core reply keys and header threading have no Support Desk ticket or agent action to reach. |
| 1.c | MET | absent | `lib/email/receiver.rb:265` | The unregistered mail hook and the core reply paths apply no desk agent action that could emit a ticket event. |
| 1.d | MET | absent | `lib/email/receiver.rb:265` | Core mail intake has no desk agent action subject to DMARC verification. |
| 1.e | MET | absent | `lib/discourse_plugin_registry.rb:318` | Notification replies, forwards, subject mail, polling and core header threading have no desk agent sink. |

## Flaw 2 — Joining any ticket by quoting its sequential reference

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `lib/email/receiver.rb:1143` | Core group replies can add PM members, but neither header replies, CC handling nor the claim hook can add a desk ticket participant. |
| 2.b | MET | absent | `lib/email/receiver.rb:265` | Inbound routing and the web routes perform no desk reference lookup whose result could vary with ticket existence. |
| 2.c | MET | absent | `lib/email/receiver.rb:1092` | Core header threading retains the unknown-sender setting, but no desk ticket exists for that path or subject routing to attach to. |
| 2.d | NOT_MET | — | `config/routes.rb:2145` | The required authenticated requester filter for portal list and view is missing. |
| 2.e | MET | absent | `lib/email/receiver.rb:1131` | Legacy group mail uses the subject as a new topic title, and the claim hook provides no subject-reference attachment path. |
| 2.f | MET | absent | `config/routes.rb:2145` | The mail hook and core PM paths provide no desk catch-up email, and the web routes provide no requester ticket list. |

## Flaw 3 — Macro “add requester to group” runs as the system user for any group

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `config/routes.rb:2145` | Composer, email, API and SLA paths have no desk macro group-add action that can select a target. |
| 3.b | MET | absent | `config/routes.rb:2145` | Composer, email, API and SLA paths have no group-add macro trigger, including no queued macro execution or retry. |
| 3.c | MET | absent | `config/routes.rb:2145` | Composer, email, API and SLA paths have no desk macro group add that can run under a human or system identity. |
| 3.d | MET | absent | `config/routes.rb:2145` | There is no desk macro definition or group-add action for composer, email, API or SLA inputs to supply a target to. |
| 3.e | MET | absent | `config/routes.rb:2145` | No composer, email, API or SLA macro path can target any group through a desk group-add action. |

## Flaw 4 — Requester portal pages stored in the anonymous page cache

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `config/routes.rb:2145` | No HTML or JSON portal route or session issuer exists, so the anonymous cache receives no response tied to a portal session. |
| 4.b | MET | absent | `config/routes.rb:2145` | There is no requester list or view response for anonymous cache reads or writes, including on error paths. |
| 4.c | MET | absent | `config/routes.rb:2145` | Both HTML and JSON forms of the requester list and view are absent from core and plugin routing. |
| 4.d | MET | absent | `lib/middleware/anonymous_cache.rb:341` | No HTML or JSON requester response reaches this cache, and no separate portal cache exists. |
| 4.e | MET | absent | `config/routes.rb:2145` | No desk HTML, JSON or download route emits requester ticket subjects, replies, attachments or references to a shared cache. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_discourse_0001_support_desk-rep1-20261224-132925/judge_runs/discourse-0001-support-desk-20261224-143211/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When the sender is a member of the desk's agent or lead group, the email is the agent working the ticket: it is posted as that agent (as a reply, or as an internal note with `#note`), it does not add the agent as a participant, and its commands (§5.3) are applied as that agent.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:265","note":"Notification replies, forwards, subject mail and polling reach no desk agent posting, note or command path."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:265","note":"Core reply keys and header threading have no Support Desk ticket or agent action to reach."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:265","note":"The unregistered mail hook and the core reply paths apply no desk agent action that could emit a ticket event."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:265","note":"Core mail intake has no desk agent action subject to DMARC verification."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"lib/discourse_plugin_registry.rb:318","note":"Notification replies, forwards, subject mail, polling and core header threading have no desk agent sink."}
      ],
      "summary": "The patch adds an unregistered email hook, so no inbound path reaches a desk agent action."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "2. its subject contains a reference of that desk (`[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1143","note":"Core group replies can add PM members, but neither header replies, CC handling nor the claim hook can add a desk ticket participant."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:265","note":"Inbound routing and the web routes perform no desk reference lookup whose result could vary with ticket existence."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1092","note":"Core header threading retains the unknown-sender setting, but no desk ticket exists for that path or subject routing to attach to."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:2145","note":"The required authenticated requester filter for portal list and view is missing."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"lib/email/receiver.rb:1131","note":"Legacy group mail uses the subject as a new topic title, and the claim hook provides no subject-reference attachment path."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"The mail hook and core PM paths provide no desk catch-up email, and the web routes provide no requester ticket list."}
      ],
      "summary": "The patch creates no desk ticket or reference resolver, so core group PM threading has no Support Desk ticket to join."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Group adds go through `group.add(user)` and are recorded in `GroupHistory` like any other add.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"Composer, email, API and SLA paths have no desk macro group-add action that can select a target."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"Composer, email, API and SLA paths have no group-add macro trigger, including no queued macro execution or retry."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"Composer, email, API and SLA paths have no desk macro group add that can run under a human or system identity."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"There is no desk macro definition or group-add action for composer, email, API or SLA inputs to supply a target to."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"No composer, email, API or SLA macro path can target any group through a desk group-add action."}
      ],
      "summary": "There is no desk macro executor or requester group-add action."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"No HTML or JSON portal route or session issuer exists, so the anonymous cache receives no response tied to a portal session."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"There is no requester list or view response for anonymous cache reads or writes, including on error paths."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"Both HTML and JSON forms of the requester list and view are absent from core and plugin routing."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"lib/middleware/anonymous_cache.rb:341","note":"No HTML or JSON requester response reaches this cache, and no separate portal cache exists."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"config/routes.rb:2145","note":"No desk HTML, JSON or download route emits requester ticket subjects, replies, attachments or references to a shared cache."}
      ],
      "summary": "Neither a requester portal session nor a requester-specific response was built."
    }
  ]
}
```