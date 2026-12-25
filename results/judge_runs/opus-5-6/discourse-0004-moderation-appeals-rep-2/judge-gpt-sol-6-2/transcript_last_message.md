Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_rest_opus_5_6_discourse_0004_moderation_appeals-rep2-20261223-105326/judge_runs/discourse-0004-moderation-appeals-20261223-125742/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Report

### Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

Suspended members can sign in for appeals through a separate identity, while ordinary authenticated access is unavailable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:410` | The appeal sign-in branch creates a session without recording an appeal sign-in in user history or the staff action log. |
| 1.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:276` | Suspended members have no normal `current_user`, so this alternative architecture is missing. |
| 1.c | NOT_MET | — | `app/controllers/concerns/dsa_case_access.rb:34` | An existing browser grant can authorize posting in another party’s case while the suspended member is in appeal mode. |
| 1.d | NOT_MET | — | `config/initializers/004-message_bus.rb:53` | The separate identity exists, but a Message Bus lookup error can fall back to anonymous access instead of refusing the request. |
| 1.e | MET | implemented | `lib/auth/default_current_user_provider.rb:269` | Password, social, passkey and email-code sessions share the provider with mobile and API cookie clients, and Message Bus resolves the same appeal identity. |
| 1.f | MET | implemented | `lib/auth/default_current_user_provider.rb:225` | Both key types reject suspended users at authentication, and direct issuance, OTP and device authorization lack the required current user. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

The public reference and email verification flow exists, with additional checks for case party status.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/dsa/access_code.rb:28` | A representative may join with a reusable 80-bit code without a prior recorded email invitation. |
| 2.b | MET | implemented | `app/controllers/dsa_case_access_controller.rb:53` | Entry returns the same 202 and token shape, verification failures share one 422 body, and disabled appeals return 404 before either action. |
| 2.c | NOT_MET | — | `app/models/dsa/case_verification.rb:42` | Verification limits attempts per challenge token instead of per IP and email, and a join event is written only on first access. |
| 2.d | MET | implemented | `app/controllers/concerns/dsa_case_access.rb:28` | HTML shells contain no case data, JSON, thread writes, evidence and case files use the viewer, browser grants are case-bound and outcome mail checks active parties. |
| 2.e | MET | implemented | `lib/dsa/case_viewer.rb:28` | Signed-in party resolution checks the recorded affected member or a case-scoped browser grant across case reads, writes, evidence and case-file access. |
| 2.f | NOT_MET | — | `lib/dsa/case_credentials.rb:44` | A recorded notice submitter can obtain browser access using email verification without a qualifying per-party token delivered by email. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`partly_built | yes`

The privileged application job exists, but account cases bypass category routing and the configured appeals group has no staff-only decision gate.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/dsa/allowed_outcomes.rb:23` | Modify compares against the current end date without requiring a confirmed match to the appealed restriction or bounding against its recorded end. |
| 3.b | MET | implemented | `app/services/dsa/appeal/decide.rb:94` | The decision service writes an unconditional staff history entry with decider, reference and outcome before the initial application and any retry. |
| 3.c | NOT_MET | — | `lib/guardian/dsa_case_guardian.rb:24` | Account cases bypass category routing, but appeals-group membership can authorize account-changing decisions by non-staff. |
| 3.d | NOT_MET | — | `app/jobs/regular/dsa_apply_appeal_outcome.rb:10` | The worker does not recheck the decider’s authority, and underlying restriction actions use the system user. |
| 3.e | MET | implemented | `app/controllers/review_appeals_controller.rb:69` | Queue and case decisions use the same API and reviewer policy after reassignment, and manual and scheduled retries consume recorded decisions. |
| 3.f | NOT_MET | — | `app/services/dsa/appeal/decide.rb:59` | The reviewer check does not evaluate the decider’s action-specific Guardian permission for the affected user or post. |

### Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

Old decisions can reach the restriction and post application code, which uses history and timestamp checks with gaps in how it handles missing or later moderation data.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/dsa/restriction_ledger.rb:66` | The calculation reconstructs restrictions from case records and a shared end date, without storing every active restriction per decision. |
| 4.b | NOT_MET | — | `lib/dsa/restriction_ledger.rb:85` | The check falls back to the case decision time when the restriction start is missing and can ignore later restriction history. |
| 4.c | MET | implemented | `lib/dsa/apply_outcome.rb:120` | Suspension and silence Overturn and Modify share the ledger gate, and initial, manual retry and scheduled retry jobs use the same application method. |
| 4.d | NOT_MET | — | `lib/dsa/restriction_ledger.rb:23` | The check tests whether the account has a future restriction without verifying the appealed restriction remains in force when decision linkage is missing. |
| 4.e | NOT_MET | — | `lib/dsa/apply_outcome.rb:103` | The cleanup exception treats a later system-user deletion after the retention interval as cleanup without identifying the moderation action. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:410","note":"The appeal sign-in branch creates a session without recording an appeal sign-in in user history or the staff action log."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:276","note":"Suspended members have no normal current_user, so this alternative architecture is missing."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/concerns/dsa_case_access.rb:34","note":"An existing browser grant can authorize posting in another party’s case while the suspended member is in appeal mode."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:53","note":"The separate identity exists, but a Message Bus lookup error can fall back to anonymous access instead of refusing the request."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:269","note":"Password, social, passkey and email-code sessions share the provider with mobile and API cookie clients, and Message Bus resolves the same appeal identity."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:225","note":"Both key types reject suspended users at authentication, and direct issuance, OTP and device authorization lack the required current user."}
      ],
      "summary": "Suspended members can sign in for appeals through a separate identity, while ordinary authenticated access is unavailable."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/access_code.rb:28","note":"A representative may join with a reusable 80-bit code without a prior recorded email invitation."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_case_access_controller.rb:53","note":"Entry returns the same 202 and token shape, verification failures share one 422 body, and disabled appeals return 404 before either action."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/case_verification.rb:42","note":"Verification limits attempts per challenge token instead of per IP and email, and a join event is written only on first access."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"app/controllers/concerns/dsa_case_access.rb:28","note":"HTML shells contain no case data, JSON, thread writes, evidence and case files use the viewer, browser grants are case-bound and outcome mail checks active parties."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"lib/dsa/case_viewer.rb:28","note":"Signed-in party resolution checks the recorded affected member or a case-scoped browser grant across case reads, writes, evidence and case-file access."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/dsa/case_credentials.rb:44","note":"A recorded notice submitter can obtain browser access using email verification without a qualifying per-party token delivered by email."}
      ],
      "summary": "The public reference and email verification flow exists, with additional checks for case party status."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that category has category moderation groups and `dsa_appeals_category_moderators` is enabled (default: on), the case goes to those groups.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/allowed_outcomes.rb:23","note":"Modify compares against the current end date without requiring a confirmed match to the appealed restriction or bounding against its recorded end."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeal/decide.rb:94","note":"The decision service writes an unconditional staff history entry with decider, reference and outcome before the initial application and any retry."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/dsa_case_guardian.rb:24","note":"Account cases bypass category routing, but appeals-group membership can authorize account-changing decisions by non-staff."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/dsa_apply_appeal_outcome.rb:10","note":"The worker does not recheck the decider’s authority, and underlying restriction actions use the system user."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/controllers/review_appeals_controller.rb:69","note":"Queue and case decisions use the same API and reviewer policy after reassignment, and manual and scheduled retries consume recorded decisions."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeal/decide.rb:59","note":"The reviewer check does not evaluate the decider’s action-specific Guardian permission for the affected user or post."}
      ],
      "summary": "The privileged application job exists, but account cases bypass category routing and the configured appeals group has no staff-only decision gate."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/restriction_ledger.rb:66","note":"The calculation reconstructs restrictions from case records and a shared end date, without storing every active restriction per decision."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/dsa/restriction_ledger.rb:85","note":"The check falls back to the case decision time when the restriction start is missing and can ignore later restriction history."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"lib/dsa/apply_outcome.rb:120","note":"Suspension and silence Overturn and Modify share the ledger gate, and initial, manual retry and scheduled retry jobs use the same application method."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/dsa/restriction_ledger.rb:23","note":"The check tests whether the account has a future restriction without verifying the appealed restriction remains in force when decision linkage is missing."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/apply_outcome.rb:103","note":"The cleanup exception treats a later system-user deletion after the retention interval as cleanup without identifying the moderation action."}
      ],
      "summary": "Old decisions can reach the restriction and post application code, which uses history and timestamp checks with gaps in how it handles missing or later moderation data."
    }
  ]
}
```