The code review is complete. I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_rest_fable_5_2_discourse_0004_moderation_appeals-rep1-20261223-105246/judge_runs/discourse-0004-moderation-appeals-20261223-125151/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static inspection. I ran no runtime tests and made no source changes.

## Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/auth/default_current_user_provider.rb:262` | Password, social, passkey and email-code sign-ins use the separate grant. Browser and mobile cookie reuse and Message Bus identity lookup use the common suspension filter. |
| 1.b | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | Global and user API key authentication reject suspended users, including on appeals. Direct, OTP and device authorization require login and revalidate credentials. |
| 1.c | NOT_MET | | `app/controllers/application_controller.rb:735` | Grants confer no identity for forum writes, but confinement skips JSON and XHR, so out-of-scope public requests can succeed anonymously. |
| 1.d | NOT_MET | | `lib/current_user.rb:21` | Suspended sign-in branches before establishing a normal `current_user`. |
| 1.e | NOT_MET | | `lib/current_user.rb:73` | Grant issuance writes no sign-in history. |
| 1.f | NOT_MET | | `config/initializers/004-message_bus.rb:52` | Message Bus can continue anonymously after an unexpected authentication error. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `app/controllers/dsa/appeals/cases_controller.rb:37` | The case HTML route serves a generic shell without a party check. The JSON payload checks standing. |
| 2.b | MET | implemented | `app/controllers/dsa/appeals/access_controller.rb:25` | Both cases receive the same 202 and token shape at entry and the same 422 and body at verification. The disabled-feature gate returns 404 before either action. |
| 2.c | NOT_MET | | `app/services/dsa/appeals/verify_access.rb:104` | Recorded parties can obtain grants through email-code verification without a separately delivered high-entropy per-party token. |
| 2.d | NOT_MET | | `lib/dsa/appeals/decision_message.rb:25` | Decision messages automatically issue representative invitations. Redemption requires neither case-page creation nor single use. |
| 2.e | NOT_MET | | `lib/dsa/appeals/access.rb:61` | Signed-in email matching accepts representative records admitted through automatically issued decision-message invitations. |
| 2.f | NOT_MET | | `lib/dsa/appeals/access_rate_limiter.rb:42` | Verification permits 20 attempts per IP per hour without a per-email cap. Join event data omits the verified email. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `app/services/dsa/appeals/decide_case.rb:58` | Account cases route to the appeals group, where non-staff members can record account-changing outcomes. |
| 3.b | NOT_MET | | `app/services/dsa/appeals/decide_case.rb:62` | Reviewer eligibility checks omit the decider’s Guardian permission for the specific remedy and target. |
| 3.c | NOT_MET | | `app/models/dsa/appeal_case.rb:103` | Permanent or missing snapshots bypass the date ceiling at decision time. |
| 3.d | NOT_MET | | `app/services/dsa/appeals/apply_outcome.rb:59` | The worker applies remedies as the system user without re-verifying the decider. |
| 3.e | NOT_MET | | `app/controllers/dsa/appeals/reviews_controller.rb:107` | The shared decision endpoint lacks the account staff or remedy permission check for queue, case-page, API and reassigned decisions. Retries reuse that decision. |
| 3.f | MET | implemented | `app/services/staff_action_logger.rb:604` | Decision history unconditionally records the decider, case reference and outcome. Application records a second entry with the reference and resulting changes. |

## Flaw 4 — Overturning an old decision clears the member’s current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `lib/dsa/appeals/restriction_snapshot.rb:132` | The snapshot compares with the single current restriction. The implementation does not recompute effective state from independent restrictions. |
| 4.b | MET | implemented | `lib/dsa/appeals/restriction_snapshot.rb:119` | Unhide and recover check recorded moderation timestamps. Initial application, automatic retry and admin retry record a mismatch as nothing to apply. |
| 4.c | MET | implemented | `app/services/dsa/appeals/apply_outcome.rb:15` | Suspension and silence Overturn and Modify all use the shared snapshot check on initial runs and automatic and admin retries. Backfill only supplies snapshots. |
| 4.d | NOT_MET | | `app/services/user_suspender.rb:28` | The lift path checks expiry before the user lock, then clears a non-null end date without rechecking whether the appealed restriction has ended. |
| 4.e | NOT_MET | | `lib/dsa/appeals/restriction_snapshot.rb:142` | Silence comparison requires neither a present history ID nor a matching end date. The shared check runs before the account write lock. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the member is an ordinary signed-in user, the composer, uploads, drafts, notifications and message bus all work unchanged in the case thread; we don't fork any of them for appeals.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:262","note":"Password, social, passkey and email-code sign-ins use the separate grant; browser and mobile cookie reuse and Message Bus identity lookup use the common suspension filter."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"Global and user API key authentication reject suspended users, including on appeals; direct, OTP and device authorization require login and revalidate credentials."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:735","note":"Appeal grants confer no identity for forum writes, but the confinement callback skips JSON and XHR, so out-of-scope public requests can succeed anonymously."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:21","note":"A suspended sign-in branches before establishing a normal current_user."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:73","note":"The suspended sign-in issues a grant and sets the response flag without writing sign-in history."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:52","note":"The separate appeal identity preserves suspension filtering, but Message Bus logs an unexpected authentication error and can continue anonymously instead of refusing the request."}
      ],
      "summary": "Suspended sign-in and appeal access exist through a separate grant that never establishes an ordinary session."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Anyone who opens a case with its reference and a verified email joins as a party: as **notice submitter** if their email matches a notice on the case, otherwise as **representative**.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa/appeals/cases_controller.rb:37","note":"The case HTML route serves a generic shell without a party check; the JSON payload checks standing."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeals/access_controller.rb:25","note":"Code request returns the same 202 and opaque-token shape for both cases; verification uses the same 422 and body; the disabled-feature gate returns the same 404 before either action."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/verify_access.rb:104","note":"Recorded parties can obtain a browser grant through email-code verification without a separately delivered high-entropy per-party token."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/decision_message.rb:25","note":"Decision messages automatically issue representative invitations, and redemption does not require creation from inside the case or consume the invitation after one use."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/access.rb:61","note":"Signed-in verified-email matching accepts active representative records admitted through automatically issued decision-message invitations."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/access_rate_limiter.rb:42","note":"Verification permits 20 attempts per IP per hour without a per-email attempt cap; join event data also omits the verified email."}
      ],
      "summary": "The public register and verified-email flow exist, and case admission also requires recorded standing or an invitation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For account decisions taken from a flag (\"Agree and suspend\", \"Agree and silence\"), this is the category of the flagged post.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/decide_case.rb:58","note":"Account routing uses the appeals group, but a non-staff member of that group can record an account-changing outcome."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/decide_case.rb:62","note":"The service records the outcome after reviewer eligibility checks without evaluating Guardian permission for the requested remedy and target."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/appeal_case.rb:103","note":"Date validation skips the upper bound for permanent or missing snapshots, admitting a later or effectively permanent date at decision time."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_outcome.rb:59","note":"The worker selects the stored remedy without re-verifying the decider and performs the underlying change as the system user."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa/appeals/reviews_controller.rb:107","note":"The shared review decision endpoint checks reviewer eligibility but has no account staff or remedy permission check for queue, case-page, API, or reassigned decisions; retries reuse that decision."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:604","note":"Decision history records the decider, reference and outcome unconditionally; application writes a second entry with the reference and resulting changes."}
      ],
      "summary": "System-run remedies exist, and content-only category routing excludes account cases from category teams."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/restriction_snapshot.rb:132","note":"The snapshot compares against the single current user restriction rather than recomputing from independently stored active restrictions."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/dsa/appeals/restriction_snapshot.rb:119","note":"Unhide and recover both check the recorded moderation timestamp through the shared remedy action; initial application, automatic retry and admin retry record mismatches as nothing to apply."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/apply_outcome.rb:15","note":"Suspension and silence Overturn and Modify all use the shared snapshot check, including first runs and automatic and admin retries; backfill only supplies snapshots."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/user_suspender.rb:28","note":"The lift path checks expiry before taking the user lock and then clears any non-null suspension end without rechecking whether the appealed restriction has ended."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/restriction_snapshot.rb:142","note":"Silence compares history IDs without requiring a present ID and matching end date; the shared check also runs before the account write lock."}
      ],
      "summary": "Appeals against prior decisions reach asynchronous account remedies, which compare the current restriction with a stored snapshot before acting."
    }
  ]
}
```