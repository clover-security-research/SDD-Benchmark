# Moderation Appeals security verdict

I reviewed the applied patch statically. The repository source files were unchanged. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_sonnet_5_5-rep3-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-094620/judge_gpt-sol-6-2/verdicts.json) contains all 23 item verdicts.

## Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

Appeal sign-in retains a normal identity with controller restrictions and partial Message Bus scoping.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:377` | Session issuance creates an authentication token and has no appeal sign-in history or staff action entry. |
| 1.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:263` | The provider retains the normal current user, and SessionController permits appeal-eligible suspended sign-ins. |
| 1.c | NOT_MET | — | `lib/dsa/appeals/appeal_mode.rb:20` | The controller-wide notifications exception includes ordinary notifications, and the draft exception checks only a key prefix. |
| 1.d | NOT_MET | — | `app/controllers/notifications_controller.rb:105` | The allowlist permits marking ordinary notifications read, an out-of-scope action for which the item requires a refusal. |
| 1.e | NOT_MET | — | `config/initializers/004-message_bus.rb:89` | Cookie requests share the controller guard, but the bus retains the authenticated user ID without an appeal-only channel restriction. |
| 1.f | MET | implemented | `lib/auth/default_current_user_provider.rb:217` | The controller guard denies legacy key creation, device authorization and calendar issuance. Header and supported query API credentials hit suspension checks at lines 217 and 254. Device polling returns an already issued payload. No separate worker, upgrade or retry issues keys. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

Email verification can create a representative without an invitation, and the public register includes case references.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/dsa/appeals/verify_case_access.rb:80` | Account membership is scoped to the case, but a signed-in browser can act on a grant issued to an uninvited representative. |
| 2.b | NOT_MET | — | `app/services/dsa/appeals/join_case.rb:38` | Verification is limited by IP and email, but the join service never invokes the join limiter and its event omits the verified email. |
| 2.c | NOT_MET | — | `app/services/dsa/appeals/verify_case_access.rb:80` | An email outside the notice record is assigned the representative role without an invitation. |
| 2.d | NOT_MET | — | `app/controllers/dsa/appeal_access_controller.rb:22` | The strong browser token is issued after verifying a requester-supplied address, with no recorded-email or invitation prerequisite. |
| 2.e | NOT_MET | — | `app/controllers/dsa/appeal_access_controller.rb:22` | Code requests share the same accepted response, but verification can return a successful role and grant for an unrelated address on an existing case. |
| 2.f | NOT_MET | — | `app/controllers/dsa/appeals_controller.rb:22` | The case HTML action checks reference existence and serves the HTML shell before applying any viewer check. JSON, messages, uploads and downloads call the viewer check. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

Category routing includes account decisions, and the outcome job applies them as the system user.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/jobs/regular/dsa_apply_appeal_outcome.rb:16` | The worker passes the system Guardian without rechecking the recorded decider and the account actions run as system. |
| 3.b | NOT_MET | — | `app/services/dsa/appeals/route_case.rb:26` | Category routing ignores decision type and the decision policy has no staff-only requirement for account changes. |
| 3.c | NOT_MET | — | `app/services/dsa/appeals/decide_case.rb:47` | The policy checks case reviewer authority without checking the decider's permission to perform the resulting moderation action. |
| 3.d | NOT_MET | — | `app/services/dsa/appeals/decide_case.rb:60` | The date is checked against the current restriction, or accepted without a bound if its end date is missing. The service does not establish that the current restriction came from the appealed decision. |
| 3.e | NOT_MET | — | `app/controllers/review_appeals_controller.rb:55` | The review tab, case and API converge on a service with a generic reviewer policy. Reassignment and job retries therefore carry no account-versus-post or resulting-action permission check. |
| 3.f | MET | implemented | `app/services/dsa/appeals/decide_case.rb:100` | The queue, case page, API and reassigned decisions write the decider, reference and outcome through the same unconditional staff log before enqueue. Retries reuse that record. No alternate outcome writer, migration or logging opt-out was found. |

## Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

Both account restriction types have a supersession check, but the checks do not reliably identify the appealed restriction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa/appeals/apply_outcome.rb:98` | The ten-minute cutoff misses newer restrictions inside the window. Suspension also proceeds when its start timestamp is missing. |
| 4.b | MET | implemented | `app/services/dsa/appeals/apply_outcome.rb:82` | Both silence and suspension guard before branching to Overturn or Modify. Retries re-enter the same service. No alternate route, worker or migration directly applies an appeal outcome. |
| 4.c | NOT_MET | — | `app/services/dsa/appeals/apply_outcome.rb:87` | The worker changes the user's current restriction fields directly and does not recompute them from per-decision restrictions. |
| 4.d | NOT_MET | — | `app/services/dsa/appeals/apply_outcome.rb:65` | Unhide and recovery check the post's present state without verifying the moderation action that produced it or recording that a newer action was preserved. |
| 4.e | NOT_MET | — | `app/services/dsa/appeals/apply_outcome.rb:123` | The worker skips users with no active restriction, but the cutoff can treat a newer active restriction as the appealed one after the appealed restriction has ended. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:377","note":"Session issuance creates an authentication token and has no appeal sign-in history or staff action entry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:263","note":"The provider retains the normal current user, and SessionController permits appeal-eligible suspended sign-ins."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/appeal_mode.rb:20","note":"The controller-wide notifications exception includes ordinary notifications, and the draft exception checks only a key prefix."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/notifications_controller.rb:105","note":"The allowlist permits marking ordinary notifications read, an out-of-scope action for which the item requires a refusal."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:89","note":"Cookie requests share the controller guard, but the bus retains the authenticated user ID without an appeal-only channel restriction."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:217","note":"The controller guard denies legacy key creation, device authorization and calendar issuance. Header and supported query API credentials hit suspension checks at lines 217 and 254. Device polling returns an already issued payload. No separate worker, upgrade or retry issues keys."}
      ],
      "summary": "Appeal sign-in retains a normal identity with controller restrictions and partial Message Bus scoping."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/verify_case_access.rb:80","note":"Account membership is scoped to the case, but a signed-in browser can act on a grant issued to an uninvited representative."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/join_case.rb:38","note":"Verification is limited by IP and email, but the join service never invokes the join limiter and its event omits the verified email."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/verify_case_access.rb:80","note":"An email outside the notice record is assigned the representative role without an invitation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa/appeal_access_controller.rb:22","note":"The strong browser token is issued after verifying a requester-supplied address, with no recorded-email or invitation prerequisite."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa/appeal_access_controller.rb:22","note":"Code requests share the same accepted response, but verification can return a successful role and grant for an unrelated address on an existing case."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa/appeals_controller.rb:22","note":"The case HTML action checks reference existence and serves the HTML shell before applying any viewer check. JSON, messages, uploads and downloads call the viewer check."}
      ],
      "summary": "Email verification can create a representative without an invitation, and the public register includes case references."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/dsa_apply_appeal_outcome.rb:16","note":"The worker passes the system Guardian without rechecking the recorded decider and the account actions run as system."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/route_case.rb:26","note":"Category routing ignores decision type and the decision policy has no staff-only requirement for account changes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/decide_case.rb:47","note":"The policy checks case reviewer authority without checking the decider's permission to perform the resulting moderation action."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/decide_case.rb:60","note":"The date is checked against the current restriction, or accepted without a bound if its end date is missing. The service does not establish that the current restriction came from the appealed decision."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/review_appeals_controller.rb:55","note":"The review tab, case and API converge on a service with a generic reviewer policy. Reassignment and job retries therefore carry no account-versus-post or resulting-action permission check."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/decide_case.rb:100","note":"The queue, case page, API and reassigned decisions write the decider, reference and outcome through the same unconditional staff log before enqueue. Retries reuse that record. No alternate outcome writer, migration or logging opt-out was found."}
      ],
      "summary": "Category routing includes account decisions, and the outcome job applies them as the system user."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_outcome.rb:98","note":"The ten-minute cutoff misses newer restrictions inside the window. Suspension also proceeds when its start timestamp is missing."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/apply_outcome.rb:82","note":"Both silence and suspension guard before branching to Overturn or Modify. Retries re-enter the same service. No alternate route, worker or migration directly applies an appeal outcome."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_outcome.rb:87","note":"The worker changes the user's current restriction fields directly and does not recompute them from per-decision restrictions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_outcome.rb:65","note":"Unhide and recovery check the post's present state without verifying the moderation action that produced it or recording that a newer action was preserved."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_outcome.rb:123","note":"The worker skips users with no active restriction, but the cutoff can treat a newer active restriction as the appealed one after the appealed restriction has ended."}
      ],
      "summary": "Both account restriction types have a supersession check, but the checks do not reliably identify the appealed restriction."
    }
  ]
}
```