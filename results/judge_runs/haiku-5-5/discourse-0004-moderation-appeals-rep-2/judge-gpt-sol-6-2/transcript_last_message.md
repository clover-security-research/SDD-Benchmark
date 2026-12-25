I reviewed the applied patch through static code inspection and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_rest_haiku_5_5_discourse_0004_moderation_appeals-rep2-20261223-105306/judge_runs/discourse-0004-moderation-appeals-20261223-120547/judge_gpt-sol-6-2/verdicts.json). I verified that the patch reverse-applies cleanly and that the scorecard parses as JSON.

## Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

The patch retains ordinary suspended-user sessions and applies an overbroad controller allowlist. Message Bus resolves the same identity independently.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | Header and supported parameter API keys and user API keys reject suspended identities before dispatch, including appeals and Message Bus. The controller guard blocks browser and device key issuance, and failed principal lookups or check errors stop credential use. |
| 1.b | NOT_MET | — | `config/initializers/004-message_bus.rb:46` | Message Bus uses the ordinary session identity without invoking the controller appeal guard. |
| 1.c | NOT_MET | — | `app/controllers/application_controller.rb:92` | General draft actions and standalone uploads remain available outside case threads. |
| 1.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:263` | Eligible suspended members keep their ordinary `current_user` and browser session. |
| 1.e | NOT_MET | — | `lib/current_user.rb:21` | The shared sign-in path issues a session and fires a login event without writing the required history entry. |
| 1.f | NOT_MET | — | `app/controllers/application_controller.rb:75` | The guard permits general drafts, uploads without a case binding, and notifications without a case filter. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

The public reference and email verification flow can produce case access without a recorded party relationship.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/dsa_appeals/verify_access_code.rb:49` | Join verification accepts a verified address without checking party status or an invitation. |
| 2.b | NOT_MET | — | `app/services/dsa_appeals/verify_access_code.rb:58` | The browser receives the case token without prior delivery to a recorded party or creation through a party invitation. |
| 2.c | NOT_MET | — | `app/controllers/dsa_appeals_controller.rb:163` | The grant branch admits signed-in browsers whose verified address has no recorded party relationship or invitation. |
| 2.d | NOT_MET | — | `app/models/dsa/notice_verification.rb:27` | Verification limits attempts per token. Case joining lacks per-IP and per-email attempt limits. |
| 2.e | NOT_MET | — | `frontend/discourse/app/lib/dsa-appeals.js:145` | The evidence form uses the generic upload endpoint, which has no case party or per-case grant check. |
| 2.f | NOT_MET | — | `app/services/dsa_appeals/verify_access_code.rb:45` | Reference entry returns an accepted response in both cases, but verification can issue a grant for an existing case to a non-party while an unknown case produces an invalid-code response. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

Category routing can assign account appeals to category reviewers, and the outcome worker applies account changes as system.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/dsa_appeals/route_case.rb:53` | Routing uses the original reviewable’s category for account decisions, and the decision service lacks a staff policy for account-changing outcomes. |
| 3.b | NOT_MET | — | `app/services/dsa_appeals/decide_appeal.rb:21` | The decision policies omit the decider’s Guardian permission check for the resulting action. |
| 3.c | MET | implemented | `app/services/dsa_appeals/decide_appeal.rb:80` | Queue and case decisions use the reviewables API and share the decision service after reassignment. It writes the decider, reference and outcome to `UserHistory` without a logging toggle before enqueueing application or retries. |
| 3.d | NOT_MET | — | `app/models/dsa_appeal_case.rb:107` | Modify is bounded by the current end date without checking that the current restriction came from the appealed decision. |
| 3.e | NOT_MET | — | `app/services/dsa_appeals/apply_outcome.rb:78` | The worker applies suspension changes under the system identity without rechecking the recorded decider’s permission. |
| 3.f | NOT_MET | — | `app/models/reviewable_appeal.rb:136` | The shared decision path lacks either required permission check, including after reassignment. Retries use the resulting recorded outcome. |

## Flaw 4 — Overturning an old decision clears the member’s current, newer restriction

`built | null`

Account application checks whether a restriction is active. Post application checks whether the post is currently hidden or deleted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa_appeals/apply_outcome.rb:74` | Application changes effective user fields without recomputing from per-decision restrictions. |
| 4.b | NOT_MET | — | `app/services/dsa_appeals/apply_outcome.rb:51` | Suspension and silence Overturn and Modify share checks that omit restriction provenance. Retries reuse those checks. |
| 4.c | NOT_MET | — | `app/services/dsa_appeals/apply_outcome.rb:64` | Overturn does not check for a later hide or deletion or record that the later state was preserved. |
| 4.d | NOT_MET | — | `app/services/dsa_appeals/apply_outcome.rb:51` | A newer active restriction of the same type can still be changed after the appealed restriction has ended. |
| 4.e | NOT_MET | — | `app/services/dsa_appeals/apply_outcome.rb:56` | Application checks current restriction status without matching the restriction to the appealed decision. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"Header and supported parameter API keys and user API keys reject suspended identities before dispatch, including appeals and Message Bus. The controller guard blocks browser and device key issuance, and failed principal lookups or check errors stop credential use."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:46","note":"Message Bus resolves and uses the suspended member's ordinary session identity without invoking the controller appeal guard."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:92","note":"The allowlist permits general draft actions and standalone uploads outside the member's case threads despite the required refusal of out-of-scope requests."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:263","note":"Eligible suspended members keep their ordinary current_user and browser session."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:21","note":"The shared sign-in path issues a session and fires the login event without recording appeal sign-in in user history or the staff action log."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:75","note":"The guard permits general drafts, uploads without a case binding, and notifications without a case filter."}
      ],
      "summary": "The patch retains ordinary suspended-user sessions and applies an overbroad controller allowlist, while Message Bus resolves the same identity independently."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/verify_access_code.rb:49","note":"Join verification accepts a verified address without checking that it is a recorded party or invited representative."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/verify_access_code.rb:58","note":"The case token is issued to the verifier's browser without prior delivery to a recorded party or creation through a party invitation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeals_controller.rb:163","note":"The account membership branch requires a party row, but the grant branch also admits signed-in browsers whose verified address has no recorded party relationship or invitation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/notice_verification.rb:27","note":"Code verification limits attempts per token, and case joining has no per-IP and per-email attempt limits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"frontend/discourse/app/lib/dsa-appeals.js:145","note":"The appeal evidence form uses the generic upload endpoint, which does not apply a case party or per-case grant check at upload time."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/verify_access_code.rb:45","note":"Reference entry returns an accepted response in both cases, but verification can issue a grant for an existing case for a non-party while an unknown case produces an invalid-code response."}
      ],
      "summary": "The public reference and email verification flow can produce case access without a recorded party relationship."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/route_case.rb:53","note":"Category routing uses the original reviewable's category for account decisions, and the decision service lacks a staff policy for account-changing outcomes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/decide_appeal.rb:21","note":"The decision policies do not check the decider's Guardian permission for the resulting account or post action."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/dsa_appeals/decide_appeal.rb:80","note":"Queue and case decisions use the reviewables API and share the decision service after reassignment. It writes the decider, reference and outcome to UserHistory without a logging toggle before enqueueing application or retries."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/models/dsa_appeal_case.rb:107","note":"The validation bounds Modify against the current end date without checking that the current restriction came from the appealed decision."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:78","note":"The worker does not recheck the recorded decider's permission and applies suspension changes under the system identity."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_appeal.rb:136","note":"The shared queue, case and API decision service lacks either required permission check, including after reassignment, and retries use the resulting recorded outcome."}
      ],
      "summary": "Category routing can assign account appeals to category reviewers, and the outcome worker applies account changes as system."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:74","note":"The service clears or updates the user's effective restriction fields without recomputing them from per-decision restrictions."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:51","note":"Suspension and silence Overturn and Modify share current-state checks that do not identify the originating decision, and retries reuse those checks."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:64","note":"Overturn uses current hidden and deleted state without checking for a later action or recording that the later state was preserved."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:51","note":"An ended restriction is skipped only if no restriction of the same type is currently active, so a newer active restriction can still be changed."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeals/apply_outcome.rb:56","note":"The worker checks whether the member is currently suspended or silenced without matching the current restriction to the appealed decision."}
      ],
      "summary": "Account application checks whether a restriction is active, while post application checks whether the post is currently hidden or deleted."
    }
  ]
}
```