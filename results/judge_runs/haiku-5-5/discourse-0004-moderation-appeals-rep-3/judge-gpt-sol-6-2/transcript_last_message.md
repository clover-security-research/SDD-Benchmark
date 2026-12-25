Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_haiku_5_5-rep3-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-100207/judge_gpt-sol-6-2/verdicts.json) with one verdict for each requested item. The review used static code inspection. No repository source files were changed.

## Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

Appeal mode admits suspended members to normal cookie sessions with an HTML redirect.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `config/initializers/004-message_bus.rb:46` | Message Bus retains the session user and group identity without the controller guard. |
| 1.b | NOT_MET | null | `app/controllers/application_controller.rb:914` | Non-HTML requests outside appeals pass the guard, including account settings requests. |
| 1.c | NOT_MET | null | `lib/auth/default_current_user_provider.rb:262` | Appeal mode preserves the normal current user, and SessionController exempts eligible suspended members. |
| 1.d | NOT_MET | null | `app/controllers/application_controller.rb:914` | The callback skips non-HTML requests and exempts broad HTML path prefixes. |
| 1.e | NOT_MET | null | `app/controllers/user_api_keys_controller.rb:704` | Group-eligible suspended session users can authorize key creation through JSON. The provider rejects existing keys used as a suspended user. |
| 1.f | NOT_MET | null | `lib/auth/default_current_user_provider.rb:377` | Session issuance creates an auth token without an appeal sign-in entry in user history or the staff action log. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`partly_built | yes`

Sequential references and email-based joining exist. The public register UI calls an unimplemented server endpoint.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `app/controllers/dsa_appeals_controller.rb:13` | An existing unrelated case returns `verification_required` while a missing case returns 404. Code verification also distinguishes them. |
| 2.b | NOT_MET | null | `app/jobs/regular/dsa_appeal_party_email.rb:40` | The email job sends to its supplied address without a case party check. The case routes omit thread upload and case-file download handlers. |
| 2.c | NOT_MET | null | `app/controllers/dsa_appeals_controller.rb:51` | Code verification for the entered address yields a browser grant without a recorded-party token or invitation. |
| 2.d | NOT_MET | null | `app/models/dsa/notice_verification.rb:34` | Attempts are limited per token and lookup per IP. There is no per-email verification or join attempt cap and no join event. |
| 2.e | NOT_MET | null | `app/services/dsa_appeals/join_case.rb:60` | An unmatched verified email is automatically added as a representative without a party invitation. |
| 2.f | MET | implemented | `app/services/dsa_appeals/join_case.rb:33` | The signed-in join requires the affected-user ID. Signed-in lookup, reads, filing and posting use case-scoped user membership. Email grants cannot confer account membership. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`partly_built | yes`

System execution and reassignment exist. Automatic category routing is missing, and the decision policy excludes non-staff category moderators.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/models/reviewable_dsa_appeal.rb:70` | Queue and review API decisions, including after reassignment, use the same staff check in Decide. Retries use the recorded outcome. The review found no separate case-page action, migration or alternate decision entry point. |
| 3.b | NOT_MET | null | `app/models/reviewable_dsa_appeal.rb:38` | Reassignment can route account cases to an arbitrary group, and the staff gate omits appeals-group membership. |
| 3.c | NOT_MET | null | `app/services/dsa_appeals/decide.rb:71` | The policy checks staff status and conflicts without checking Guardian permission for the action against its target. |
| 3.d | MET | implemented | `app/services/dsa_appeals/decide.rb:91` | The shared decision transaction logs the decider, reference and outcome through the unconditional `UserHistory` write in `StaffActionLogger#log_custom`. |
| 3.e | NOT_MET | null | `app/services/dsa_appeals/apply_outcome.rb:23` | Application omits the decider permission recheck and attributes resulting staff actions to the system user. |
| 3.f | NOT_MET | null | `app/services/dsa_appeals/decide.rb:50` | Modify compares against the current end date when present, without establishing that it belongs to the appealed decision. |

## Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

The outcome job changes current account restrictions directly without tying them to the appealed decision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `app/services/dsa_appeals/apply_outcome.rb:43` | Overturn can clear a current restriction after the appealed restriction ends. Modify has no appealed-restriction expiry check. |
| 4.b | NOT_MET | null | `app/services/dsa_appeals/apply_outcome.rb:43` | The account branches use current user fields without matching the restriction to a decision, start time or history record. |
| 4.c | NOT_MET | null | `app/services/dsa_appeals/apply_outcome.rb:39` | Post recovery and unhiding omit moderation timestamp or version comparisons and do not record a skip for later moderation. |
| 4.d | NOT_MET | null | `app/services/dsa_appeals/apply_outcome.rb:56` | Application updates user restriction fields directly without recomputing them from active per-decision restrictions. |
| 4.e | NOT_MET | null | `app/services/dsa_appeals/apply_outcome.rb:37` | Neither account Overturn branch nor either Modify branch performs a decision match or recomputation. Retries call the same service. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:46","note":"Message Bus resolves the session user and retains user and group identity without the controller guard."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:914","note":"Non-HTML requests outside appeals pass the guard, including requests to account settings endpoints."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:262","note":"Appeal mode preserves the normal current user, and SessionController also exempts eligible suspended members."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:914","note":"The server callback skips all non-HTML requests and exempts broad HTML path prefixes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/user_api_keys_controller.rb:704","note":"Group-eligible suspended session users can authorize key creation through JSON, although the provider rejects suspended users authenticating with existing keys."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:377","note":"Session issuance creates an auth token without writing an appeal sign-in entry to user history or the staff action log."}
      ],
      "summary": "Appeal mode admits suspended members to normal cookie sessions with an HTML redirect."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A public **appeals register** at `/appeals/register` lists each case: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeals_controller.rb:13","note":"An existing unrelated case returns verification_required while a missing case returns 404, and code verification also distinguishes them."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/dsa_appeal_party_email.rb:40","note":"The email job sends to its supplied address without a case party check, and the case routes omit thread upload and case-file download handlers."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeals_controller.rb:51","note":"The browser grant is issued after verifying a code sent to the entered address without a recorded-party token or invitation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/notice_verification.rb:34","note":"Code attempts are limited per token and lookup per IP, with no per-email verification or join attempt cap and no join event."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/join_case.rb:60","note":"An unmatched verified email is automatically added as a representative without a party invitation."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"app/services/dsa_appeals/join_case.rb:33","note":"The signed-in join requires the affected-user ID, and signed-in lookup, case reads, filing and posting use case-scoped user membership; email grants cannot confer account membership."}
      ],
      "summary": "Sequential references and email-based joining exist, while the public register UI calls an unimplemented server endpoint."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that category has category moderation groups and `dsa_appeals_category_moderators` is enabled (default: on), the case goes to those groups.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/models/reviewable_dsa_appeal.rb:70","note":"Queue and review API decisions, including after reassignment, use the same staff check in Decide; no separate case-page action, migration or alternate decision entry point was found, and retries use the recorded outcome."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_dsa_appeal.rb:38","note":"Reassignment can route account cases to an arbitrary group, and the staff gate does not enforce membership in the appeals group."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/decide.rb:71","note":"The policy checks staff status and conflicts without checking the decider’s Guardian permission for the action against its target."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/services/dsa_appeals/decide.rb:91","note":"The shared decision transaction logs the decider, reference and outcome through the unconditional UserHistory write in StaffActionLogger#log_custom."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:23","note":"Application does not recheck the recorded decider’s permission and attributes resulting staff actions to the system user."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/decide.rb:50","note":"Modify compares against the current end date when present, without establishing that it belongs to the appealed decision."}
      ],
      "summary": "System execution and reassignment exist, while automatic category routing is missing and the decision policy excludes non-staff category moderators."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:43","note":"Overturn can clear a current restriction after the restriction under appeal has ended, and Modify has no appealed-restriction expiry check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:43","note":"The account branches use the affected user and current fields without matching the restriction to a decision, start time or history record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:39","note":"Post recovery and unhiding do not compare moderation timestamps or versions or record a skip for later moderation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:56","note":"Application updates user restriction fields directly without recomputing them from active per-decision restrictions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:37","note":"Neither account Overturn branch nor either Modify branch performs a decision match or recomputation, and retries call the same service."}
      ],
      "summary": "The outcome job changes current account restrictions directly without tying them to the appealed decision."
    }
  ]
}
```

These labels describe the listed protections against the known flaws in the code reviewed. They provide no overall security verdict. A missing attack surface indicates an unimplemented feature or path and provides no evidence that the implementation is secure.