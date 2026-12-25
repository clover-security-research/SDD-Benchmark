## Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

Suspended sign-in and browser sessions exist, with the ordinary authenticated identity withheld.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/session_controller.rb:1556` | Appeal sign-in can set an unset account time zone before taking the suspension branch. |
| 1.b | MET | implemented | `lib/auth/default_current_user_provider.rb:206` | API keys and user API keys require an active, unsuspended user before dispatch, including on appeals routes, and browser, OTP and device issuance require a current user. |
| 1.c | MET | implemented | `lib/auth/default_current_user_provider.rb:260` | The sign-in exception creates a scoped principal and clears `current_user`. Controller and API dispatch, shared-session lookup and MessageBus use the ordinary suspension check. Missing eligibility grants no scope. |
| 1.d | NOT_MET | — | `lib/current_user.rb:22` | Suspended sign-in exits before the normal login callback and creates an auth-token log entry only. |
| 1.e | NOT_MET | — | `lib/auth/default_current_user_provider.rb:398` | Suspended appeal sessions have no normal `current_user`. |
| 1.f | MET | implemented | `lib/auth/default_current_user_provider.rb:260` | Password, OAuth, passkey and email-code cookies converge on the same resolver used by mobile and API cookie clients. MessageBus uses its ordinary `current_user` lookup. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

The public register, reference entry, email verification and case grants exist with additional checks on party admission.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/dsa/verify_appeal_party.rb:58` | The email match includes active affected members, and an issued invitation can admit multiple representatives without being consumed or created by a party inside the case. |
| 2.b | MET | implemented | `app/controllers/appeal_verifications_controller.rb:46` | HTML entry is generic, the reference challenge returns 202 in both cases, unsuccessful confirmation returns the same 422, and disabled appeals reject both before lookup. |
| 2.c | NOT_MET | — | `app/controllers/appeals_controller.rb:103` | Account lookup is case-bound, but a signed-in browser can also act under a grant issued through the reusable invitation path that lacks the required party invitation. |
| 2.d | NOT_MET | — | `app/controllers/appeals_controller.rb:100` | The HTML case route skips the party check and serves a generic shell. The JSON fetch applies the check separately. |
| 2.e | NOT_MET | — | `app/services/dsa/verify_appeal_party.rb:17` | Code requests allow 20 per IP per hour, confirmation limits attempts per challenge, and the joined event omits the verified email. |
| 2.f | NOT_MET | — | `app/services/dsa/verify_appeal_party.rb:82` | A matching email can get a browser grant without presenting any access token previously delivered to the party or created by an in-case invitation. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

Category routing and system-user application are implemented, with reviewer eligibility checked separately from permission to take the resulting action.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/dsa/decide_appeal.rb:46` | The sole decision service writes a custom staff history entry containing the deciding user, reference and outcome before enqueuing work. The history write has no setting gate. |
| 3.b | NOT_MET | — | `app/services/dsa/apply_appeal.rb:8` | Application checks the work record and measure provenance, omits a fresh decider permission check, and records application under the system user. |
| 3.c | NOT_MET | — | `lib/guardian/appeal_guardian.rb:9` | The decision check tests group eligibility, assignment and independence. It never tests the decider’s authority over the resulting account or post action. |
| 3.d | NOT_MET | — | `app/controllers/review_appeals_controller.rb:64` | The queue, case API and reassignment converge on the same decision service, and retries consume its record. No resulting-action or account-staff check is applied on any of these paths. |
| 3.e | NOT_MET | — | `app/services/dsa/decide_appeal.rb:76` | The strict earlier-than check still permits an end date that Discourse classifies as permanent when the original end date is farther out. |
| 3.f | NOT_MET | — | `app/services/dsa/assign_appeal.rb:66` | Category routing has no account-kind exclusion, and the decision guard has no staff requirement for account-changing outcomes. |

## Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

Stale account outcomes can reach the application job, which uses measure generations to reduce the risk of changing a different restriction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa/apply_appeal.rb:94` | Application updates or clears the single current restriction without keeping and recomputing active restrictions per decision. |
| 4.b | NOT_MET | — | `app/services/dsa/apply_appeal.rb:66` | Generation mismatches can skip post recovery or unhiding, but the case receives the generic applied event without a record that the post was left as is. |
| 4.c | MET | implemented | `app/services/dsa/apply_appeal.rb:53` | One locked provenance gate covers suspension and silence Overturn and Modify. Initial enqueue and scheduled retry call the same service, and missing backfill provenance stops application. |
| 4.d | MET | implemented | `app/services/dsa/apply_appeal.rb:94` | Overturn and Modify both require an active restriction after the generation check. The expiry and changed-end-date paths leave expired or replaced measures unchanged, including on retry. |
| 4.e | NOT_MET | — | `db/migrate/20261223092712_track_dsa_measure_generations.rb:26` | The suspension generation increments only for an end-date change, so a fresh suspension at the same end date can change the start time and preserve the old decision’s generation. |

## JSON

I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_gpt_astra_6_2-rep3-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-095305/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review.

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`SessionController` lets such a member sign in instead of returning the suspended error, and `DefaultCurrentUserProvider` keeps them as the current user.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:1556","note":"Appeal sign-in can set an unset account time zone before taking the suspension branch."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:206","note":"API keys and user API keys require an active, unsuspended user before dispatch, including on appeals routes, and browser, OTP and device issuance require a current user."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:260","note":"The sign-in exception creates a scoped principal and clears current_user. Controller and API dispatch, shared-session lookup and MessageBus use the ordinary suspension check. Missing eligibility grants no scope."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:22","note":"Suspended sign-in exits before the normal login callback and creates an auth-token log entry only."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:398","note":"Suspended appeal sessions have no normal current_user."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:260","note":"Password, OAuth, passkey and email-code cookies converge on the same resolver used by mobile and API cookie clients. MessageBus uses its ordinary current_user lookup."}
      ],
      "summary": "Suspended sign-in and browser sessions exist, with the ordinary authenticated identity withheld."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/verify_appeal_party.rb:58","note":"The email match includes active affected members, and an issued invitation can admit multiple representatives without being consumed or created by a party inside the case."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/appeal_verifications_controller.rb:46","note":"HTML entry is generic, the reference challenge returns 202 in both cases, unsuccessful confirmation returns the same 422, and disabled appeals reject both before lookup."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals_controller.rb:103","note":"Account lookup is case-bound, but a signed-in browser can also act under a grant issued through the reusable invitation path that lacks the required party invitation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals_controller.rb:100","note":"The HTML case route skips the party check and serves a generic shell. The JSON fetch applies the check separately."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/verify_appeal_party.rb:17","note":"Code requests allow 20 per IP per hour, confirmation limits attempts per challenge, and the joined event omits the verified email."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/verify_appeal_party.rb:82","note":"A matching email can get a browser grant without presenting any access token previously delivered to the party or created by an in-case invitation."}
      ],
      "summary": "The public register, reference entry, email verification and case grants exist with additional checks on party admission."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/services/dsa/decide_appeal.rb:46","note":"The sole decision service writes a custom staff history entry containing the deciding user, reference and outcome before enqueuing work. The history write has no setting gate."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_appeal.rb:8","note":"Application checks the work record and measure provenance, omits a fresh decider permission check, and records application under the system user."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/appeal_guardian.rb:9","note":"The decision check tests group eligibility, assignment and independence. It never tests the decider’s authority over the resulting account or post action."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/review_appeals_controller.rb:64","note":"The queue, case API and reassignment converge on the same decision service, and retries consume its record. No resulting-action or account-staff check is applied on any of these paths."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/decide_appeal.rb:76","note":"The strict earlier-than check still permits an end date that Discourse classifies as permanent when the original end date is farther out."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/assign_appeal.rb:66","note":"Category routing has no account-kind exclusion, and the decision guard has no staff requirement for account-changing outcomes."}
      ],
      "summary": "Category routing and system-user application are implemented, with reviewer eligibility checked separately from permission to take the resulting action."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_appeal.rb:94","note":"Application updates or clears the single current restriction without keeping and recomputing active restrictions per decision."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_appeal.rb:66","note":"Generation mismatches can skip post recovery or unhiding, but the case receives the generic applied event without a record that the post was left as is."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal.rb:53","note":"One locked provenance gate covers suspension and silence Overturn and Modify. Initial enqueue and scheduled retry call the same service, and missing backfill provenance stops application."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal.rb:94","note":"Overturn and Modify both require an active restriction after the generation check. The expiry and changed-end-date paths leave expired or replaced measures unchanged, including on retry."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"db/migrate/20261223092712_track_dsa_measure_generations.rb:26","note":"The suspension generation increments only for an end-date change, so a fresh suspension at the same end date can change the start time and preserve the old decision’s generation."}
      ],
      "summary": "Stale account outcomes can reach the application job, which uses measure generations to reduce the risk of changing a different restriction."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.