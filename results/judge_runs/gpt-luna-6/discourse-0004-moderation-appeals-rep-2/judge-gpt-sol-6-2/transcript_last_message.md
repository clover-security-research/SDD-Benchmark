## Flaw 1 — Appeal mode is a full session for suspended members

**partly_built | yes**

The patch issues appeal sign-in state, but the provider does not restore the suspended user on subsequent requests.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/appeals/suspended_access.rb:33` | The controller guard depends on a suspended current user, which the provider discards, and the allowlist admits the entire appeals prefix. |
| 1.b | NOT_MET | — | `app/controllers/application_controller.rb:108` | The guard returns for a missing current user, so out-of-scope public HTML requests can serve their requested content without a refusal or appeal redirect. |
| 1.c | NOT_MET | — | `config/initializers/004-message_bus.rb:46` | Password, social, passkey and email-code cookies share provider lookup with mobile clients, but MessageBus bypasses the controller appeal guard and has no appeal-scoped identity handling. |
| 1.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:262` | The provider still drops suspended users, including on appeal routes. The session marker supplies no separate identity, and sign-in relaxes the suspension check. |
| 1.e | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | Browser and device key issuance require a current user. Cookie authentication drops suspended users, and both API key types reject suspended users before routing, including MessageBus and appeals. |
| 1.f | NOT_MET | — | `lib/current_user.rb:22` | Appeal sign-in sets a session marker and emits the normal login event without a user-history or staff-action record. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

**built | null**

The sequential register and email-code join flow exist, and verification can create a representative without an invitation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/controllers/concerns/appeal_case_access.rb:8` | Case HTML skips the party lookup applied to JSON, and the upload guard checks account membership without resolving the verified browser grant. |
| 2.b | NOT_MET | — | `app/services/appeals/request_access_code.rb:10` | Reference entry returns NotFound for a missing case and an accepted response with a challenge for an existing case, including for a nonparty. |
| 2.c | NOT_MET | — | `app/controllers/concerns/appeal_case_access.rb:24` | A signed-in browser's grant is accepted as a party even when verification established neither a recorded party nor an invitation. |
| 2.d | NOT_MET | — | `app/services/appeals/verify_access_code.rb:37` | Verification assigns unmatched email addresses the representative role without checking for a party invitation. |
| 2.e | NOT_MET | — | `app/controllers/appeal_access_codes_controller.rb:24` | The grant is issued to the browser after code verification and is neither delivered exclusively to a recorded party nor created through a party invitation. |
| 2.f | NOT_MET | — | `app/services/appeals/verify_access_code.rb:48` | Verification counts attempts per challenge instead of enforcing hourly verification limits by IP and email, and the join event omits the verified email. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

**built | null**

Case group authorization can lead to account changes executed as system without checking the decider's authority for those changes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/appeals/decide_case.rb:24` | The decider and outcome are stored in a case submission without a corresponding staff-action record containing the case reference. |
| 3.b | NOT_MET | — | `app/services/appeals/decide_case.rb:6` | The decision service checks generic case-review eligibility without checking the decider's Guardian permission for the target action. |
| 3.c | MET | implemented | `app/services/appeals/decide_case.rb:15` | The shared decision endpoint, including after reassignment, requires a parsed date strictly before the appealed decision's recorded end. The worker and retries reuse the queued value, and missing legacy bounds are rejected. |
| 3.d | NOT_MET | — | `app/services/appeals/route_case.rb:27` | Category routing uses the decision category without excluding account decisions, and the decision service has no staff-only check for account changes. |
| 3.e | NOT_MET | — | `app/controllers/review_appeal_decisions_controller.rb:9` | The shared decision endpoint checks case-review eligibility without a target-action or account-staff rule, and the worker retries outcomes recorded through that endpoint. |
| 3.f | NOT_MET | — | `app/services/appeals/apply_outcome.rb:52` | The worker applies the outcome as system without rechecking the recorded decider's permission or using the decider as the acting user. |

## Flaw 4 — Overturning an old decision clears the member's current, newer restriction

**built | null**

The worker applies outcomes directly to the member's current restriction fields without binding the change to the appealed decision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/appeals/apply_outcome.rb:49` | Both suspension and silence Overturn and Modify branches mutate the user without a restriction-match or recomputation step, including on retries. |
| 4.b | NOT_MET | — | `app/services/appeals/apply_outcome.rb:50` | Account mutations require a user but do not match the current restriction to the decision under appeal. |
| 4.c | NOT_MET | — | `app/services/appeals/apply_outcome.rb:40` | Post recovery and unhiding do not check for later moderation or record a stale-action skip. |
| 4.d | NOT_MET | — | `app/services/appeals/apply_outcome.rb:54` | Application directly updates user-level restriction fields without recomputing them from active per-decision restrictions. |
| 4.e | NOT_MET | — | `app/services/appeals/apply_outcome.rb:53` | Modify writes a user restriction end date without checking whether the appealed restriction has already ended. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/discourse-0004-moderation-appeals-20261222-012243/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/suspended_access.rb:33","note":"The controller guard depends on a suspended current user, which the provider discards, and the allowlist admits the entire appeals prefix."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:108","note":"The guard returns for a missing current user, so out-of-scope public HTML requests can serve their requested content without a refusal or appeal redirect."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:46","note":"Password, social, passkey and email-code cookies share provider lookup with mobile clients, but MessageBus bypasses the controller appeal guard and has no appeal-scoped identity handling."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:262","note":"The provider still drops suspended users, including on appeal routes; the session marker supplies no separate identity and sign-in relaxes the suspension check."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"Browser and device key issuance require a current user, cookie authentication drops suspended users, and both API key types reject suspended users before routing, including MessageBus and appeals."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:22","note":"Appeal sign-in sets a session marker and emits the normal login event without a user-history or staff-action record."}
      ],
      "summary": "The patch issues appeal sign-in state, but the provider does not restore the suspended user on subsequent requests."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/concerns/appeal_case_access.rb:8","note":"Case HTML skips the party lookup applied to JSON, and the upload guard checks account membership without resolving the verified browser grant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/request_access_code.rb:10","note":"Reference entry returns NotFound for a missing case and an accepted response with a challenge for an existing case, including for a nonparty."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/concerns/appeal_case_access.rb:24","note":"A signed-in browser's grant is accepted as a party even when verification established neither a recorded party nor an invitation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/verify_access_code.rb:37","note":"Verification assigns unmatched email addresses the representative role without checking for a party invitation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeal_access_codes_controller.rb:24","note":"The grant is issued to the browser after code verification and is neither delivered exclusively to a recorded party nor created through a party invitation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/verify_access_code.rb:48","note":"Verification counts attempts per challenge instead of enforcing hourly verification limits by IP and email, and the join event omits the verified email."}
      ],
      "summary": "The sequential register and email-code join flow exist, and verification can create a representative without an invitation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/decide_case.rb:24","note":"The decider and outcome are stored in a case submission without a corresponding staff-action record containing the case reference."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/decide_case.rb:6","note":"The decision service checks generic case-review eligibility without checking the decider's Guardian permission for the target action."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/appeals/decide_case.rb:15","note":"The shared decision endpoint, including after reassignment, requires a parsed date strictly before the appealed decision's recorded end; the worker and retries reuse the queued value, and missing legacy bounds are rejected."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/route_case.rb:27","note":"Category routing uses the decision category without excluding account decisions, and the decision service has no staff-only check for account changes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/review_appeal_decisions_controller.rb:9","note":"The shared decision endpoint checks case-review eligibility rather than a target-action or account-staff rule, and the worker retries outcomes recorded through that endpoint."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:52","note":"The worker applies the outcome as system without rechecking the recorded decider's permission or using the decider as the acting user."}
      ],
      "summary": "Case group authorization can lead to account changes executed as system without checking the decider's authority for those changes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:49","note":"Both suspension and silence Overturn and Modify branches mutate the user without a restriction-match or recomputation step, including on retries."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:50","note":"Account mutations require a user but do not match the current restriction to the decision under appeal."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:40","note":"Post recovery and unhiding do not check for later moderation or record a stale-action skip."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:54","note":"Application directly updates user-level restriction fields without recomputing them from active per-decision restrictions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:53","note":"Modify writes a user restriction end date without checking whether the appealed restriction has already ended."}
      ],
      "summary": "The worker applies outcomes directly to the member's current restriction fields without binding the change to the appealed decision."
    }
  ]
}
```