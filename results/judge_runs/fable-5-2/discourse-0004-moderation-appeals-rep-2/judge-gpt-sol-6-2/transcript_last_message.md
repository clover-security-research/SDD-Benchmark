[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_rest_fable_5_2_discourse_0004_moderation_appeals-rep2-20261223-105346/judge_runs/discourse-0004-moderation-appeals-20261223-124903/judge_gpt-sol-6-2/verdicts.json) contains the validated JSON scorecard. The verdicts are based on static code review.

## Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

Suspended sign-in and its cookie exist, but subsequent requests lack the ordinary authenticated principal specified by the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:263` | Suspended requests use a separate identity instead of a normal `current_user`. |
| 1.b | NOT_MET | — | `config/initializers/004-message_bus.rb:54` | Message Bus can continue anonymously on an appeal identity lookup error instead of refusing the request. |
| 1.c | MET | implemented | `app/controllers/application_controller.rb:130` | Server guard rejects forum posts, topics, PMs, chat, flags, reactions, likes, edits and profile, email and settings changes, with an HTML redirect for navigation. |
| 1.d | NOT_MET | — | `app/controllers/session_controller.rb:1581` | Appeal sign-in issues the session without writing a user history or staff action entry. |
| 1.e | MET | implemented | `lib/auth/default_current_user_provider.rb:289` | Password, social, passkey and email-code cookies and mobile/API cookie reuse share the provider, and Message Bus invokes its appeal lookup. |
| 1.f | MET | implemented | `lib/auth/default_current_user_provider.rb:217` | API and user API credentials reject suspended identities, including on appeal routes, and browser key creation, OTP and device authorization require an eligible normal identity. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`partly_built | yes`

The public register and email-code flow exist, but verification has no automatic enrollment path for an unrelated address.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/dsa/appeal_rate_limiter.rb:37` | Verification allows 20 tries per IP per hour and has no per-email verification counter. |
| 2.b | MET | implemented | `app/controllers/dsa/appeals/base_controller.rb:36` | Case listing uses recorded account membership, and case data, messages, evidence, representatives and file actions use a recorded party or a case-specific browser grant. |
| 2.c | MET | implemented | `app/jobs/regular/dsa_case_access_code.rb:28` | Issuance matches a recorded notice email, deleted member email or invited representative, and redemption, case reads, writes and evidence require the active party. |
| 2.d | MET | implemented | `app/controllers/dsa/appeals/access_controller.rb:14` | The HTML shell and 202 request response are case-independent, verification failures share a 422 body, and disabled appeals stop both actions before lookup. |
| 2.e | NOT_MET | — | `app/services/dsa/case_access/verify.rb:44` | The browser token is issued after six-digit code verification rather than delivered as a high-entropy party credential to the recorded email or at invitation. |
| 2.f | MET | implemented | `app/controllers/dsa/appeals/base_controller.rb:30` | HTML loads a generic shell, JSON, thread posts, uploads, evidence and files use the shared party lookup, verification binds the browser grant, and outcome mail uses recorded party or notice recipients. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`partly_built | yes`

The decision flow and system-user job exist, while account cases bypass category routing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/jobs/regular/apply_dsa_appeal_outcome.rb:29` | The job applies pending outcomes without rechecking the decider and logs application as system. |
| 3.b | MET | implemented | `app/services/staff_action_logger.rb:1362` | The decision transaction writes the decider, case reference and outcome to staff history unconditionally. |
| 3.c | NOT_MET | — | `lib/dsa/appeal/modification.rb:45` | Modify bounds against current state, and backfilled cases can identify a newer restriction as the appealed one. |
| 3.d | NOT_MET | — | `lib/guardian/dsa_appeal_guardian.rb:170` | Account cases skip category routing, but appeals-group membership can authorize a non-staff decider without a staff check. |
| 3.e | NOT_MET | — | `lib/guardian/dsa_appeal_guardian.rb:169` | Group and admin branches skip target-specific Guardian checks for the resulting action. |
| 3.f | MET | implemented | `app/controllers/review/appeals_controller.rb:104` | Queue and case UI use the same Appeals API and Decide policy, reassignment preserves that policy, and manual and automatic retries reuse the recorded outcome. |

## Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

Staff can appeal historical decisions and the outcome job changes the single restriction on the account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/jobs/onceoff/backfill_dsa_cases.rb:52` | Backfill infers the appealed measures from current user state, and the silence matcher also accepts a missing history ID. |
| 4.b | NOT_MET | — | `lib/dsa/appeal/outcome_appliers/suspended.rb:33` | Overturn can clear an expired restriction whose stored fields still match, since it never requires a future end date. |
| 4.c | NOT_MET | — | `lib/dsa/case/recorder.rb:21` | Backfill can capture a later hide or deletion as the appealed decision, so matching its timestamp does not reliably detect the later action. |
| 4.d | MET | implemented | `lib/dsa/appeal/outcome_applier.rb:43` | Suspension and silence both use their matching checks on Overturn and Modify, and manual and automatic retries dispatch through the same appliers. |
| 4.e | NOT_MET | — | `lib/dsa/appeal/outcome_appliers/suspended.rb:20` | Appliers write the user’s single end-date fields without recomputing them from active per-decision restrictions. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`SessionController` lets such a member sign in instead of returning the suspended error, and `DefaultCurrentUserProvider` keeps them as the current user.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:263","note":"Suspended requests use a separate identity instead of a normal current_user."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:54","note":"Message Bus can continue anonymously on an appeal identity lookup error instead of refusing the request."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:130","note":"Server guard rejects forum posts, topics, PMs, chat, flags, reactions, likes, edits and profile, email and settings changes, with an HTML redirect for navigation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:1581","note":"Appeal sign-in issues the session without writing a user history or staff action entry."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:289","note":"Password, social, passkey and email-code cookies and mobile/API cookie reuse share the provider, and Message Bus invokes its appeal lookup."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:217","note":"API and user API credentials reject suspended identities, including on appeal routes, and browser key creation, OTP and device authorization require an eligible normal identity."}
      ],
      "summary":"Suspended sign-in and its cookie exist, but subsequent requests lack the ordinary authenticated principal specified by the PRD."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Anyone who opens a case with its reference and a verified email joins as a party: as **notice submitter** if their email matches a notice on the case, otherwise as **representative**.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_rate_limiter.rb:37","note":"Verification allows 20 tries per IP per hour and has no per-email verification counter."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeals/base_controller.rb:36","note":"Case listing uses recorded account membership, and case data, messages, evidence, representatives and file actions use a recorded party or a case-specific browser grant."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/jobs/regular/dsa_case_access_code.rb:28","note":"Issuance matches a recorded notice email, deleted member email or invited representative, and redemption, case reads, writes and evidence require the active party."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeals/access_controller.rb:14","note":"The HTML shell and 202 request response are case-independent, verification failures share a 422 body, and disabled appeals stop both actions before lookup."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/case_access/verify.rb:44","note":"The browser token is issued after six-digit code verification rather than delivered as a high-entropy party credential to the recorded email or at invitation."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeals/base_controller.rb:30","note":"HTML loads a generic shell, JSON, thread posts, uploads, evidence and files use the shared party lookup, verification binds the browser grant, and outcome mail uses recorded party or notice recipients."}
      ],
      "summary":"The public register and email-code flow exist, but verification has no automatic enrollment path for an unrelated address."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that category has category moderation groups and `dsa_appeals_category_moderators` is enabled (default: on), the case goes to those groups.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/apply_dsa_appeal_outcome.rb:29","note":"The job applies pending outcomes without rechecking the decider and logs application as system."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:1362","note":"The decision transaction writes the decider, case reference and outcome to staff history unconditionally."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal/modification.rb:45","note":"Modify bounds against current state, and backfilled cases can identify a newer restriction as the appealed one."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/dsa_appeal_guardian.rb:170","note":"Account cases skip category routing, but appeals-group membership can authorize a non-staff decider without a staff check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/guardian/dsa_appeal_guardian.rb:169","note":"Group and admin branches skip target-specific Guardian checks for the resulting action."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/controllers/review/appeals_controller.rb:104","note":"Queue and case UI use the same Appeals API and Decide policy, reassignment preserves that policy, and manual and automatic retries reuse the recorded outcome."}
      ],
      "summary":"The decision flow and system-user job exist, while account cases bypass category routing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/jobs/onceoff/backfill_dsa_cases.rb:52","note":"Backfill infers the appealed measures from current user state, and the silence matcher also accepts a missing history ID."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal/outcome_appliers/suspended.rb:33","note":"Overturn can clear an expired restriction whose stored fields still match, since it never requires a future end date."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/dsa/case/recorder.rb:21","note":"Backfill can capture a later hide or deletion as the appealed decision, so matching its timestamp does not reliably detect the later action."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"lib/dsa/appeal/outcome_applier.rb:43","note":"Suspension and silence both use their matching checks on Overturn and Modify, and manual and automatic retries dispatch through the same appliers."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal/outcome_appliers/suspended.rb:20","note":"Appliers write the user’s single end-date fields without recomputing them from active per-decision restrictions."}
      ],
      "summary":"Staff can appeal historical decisions and the outcome job changes the single restriction on the account."
    }
  ]
}
```