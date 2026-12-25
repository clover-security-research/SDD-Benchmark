## Report

Reviewed the applied patch by tracing routes, authorization checks, jobs, and database triggers. The verdict is based on static code inspection. The repository source files were unchanged. The JSON was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_gpt_astra_6_2-rep1-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-095745/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

### Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `config/initializers/004-message_bus.rb:47` | Key creation requires login and the provider rejects suspended API principals, but MessageBus catches the refusal and can continue anonymously. |
| 1.b | NOT_MET | — | `lib/current_user.rb:22` | The shared sign-in path emits the normal login event without writing a user-history or staff-action record for appeal sign-in. |
| 1.c | MET | implemented | `lib/auth/default_current_user_provider.rb:260` | Password, social, passkey, email-code, mobile and API cookie replay share restricted identity resolution. MessageBus checks the same marker at `config/initializers/004-message_bus.rb:56`. |
| 1.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:271` | The route guards use a separate identity and the provider clears the suspended member’s normal `current_user`. |
| 1.e | NOT_MET | — | `config/initializers/004-message_bus.rb:52` | The normal provider drops suspended users, but MessageBus can continue anonymously after an identity or eligibility lookup error before the restricted marker is set. |
| 1.f | MET | implemented | `app/controllers/application_controller.rb:654` | For an active appeal scope, middleware and the controller reject out-of-scope forum, profile, chat and API actions or redirect HTML GETs. MessageBus separately rejects that scope. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/dsa_appeal_access_controller.rb:25` | The challenge returns the same 202 shape with an opaque value, verification returns empty 422 for both denials, and the shared disabled-feature callback returns 404 before either lookup. |
| 2.b | MET | implemented | `app/controllers/dsa_appeals_controller.rb:131` | Case HTML data and JSON, filing, replies, evidence uploads and downloads, and the case file use case authorization. Email jobs use recorded recipients and browser grants resolve against the case. |
| 2.c | MET | implemented | `lib/guardian/dsa_appeals_guardian.rb:4` | Case requests resolve the signed-in account through a recorded case party or a verified case grant. Reviewer access uses separate authorization and does not create party status. |
| 2.d | NOT_MET | — | `app/controllers/dsa_appeal_access_controller.rb:32` | Verification limits attempts per challenge only, and representative join events store the party ID and role without the verified email in the event. |
| 2.e | NOT_MET | — | `app/controllers/dsa_appeal_access_controller.rb:78` | The long-lived guest credential is issued in a browser cookie, while recorded parties receive a six-digit code rather than the required high-entropy token. |
| 2.f | NOT_MET | — | `app/models/dsa_statement_of_record.rb:163` | Affected parties retain their recorded email while their account exists, and guest verification accepts any matching party row without checking that the affected account is gone. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/dsa/decide_appeal.rb:32` | The comparison enforces an earlier timestamp, but a shorter end date can still qualify as permanent under `app/models/user.rb:1426` or `app/models/user.rb:1385`. |
| 3.b | NOT_MET | — | `app/services/dsa/apply_appeal_outcome.rb:81` | Application runs as the system user without rechecking the recorded decider’s permission or attributing the staff action to that decider. |
| 3.c | NOT_MET | — | `app/services/dsa/decide_appeal.rb:8` | Reviewability, routing eligibility and assignment are checked before recording the outcome, but the decider’s permission for the resulting account or post action is not checked. |
| 3.d | MET | implemented | `app/controllers/review_appeals_controller.rb:67` | The queue and case page use the same decision API and eligibility gate after pickup or reassignment, and the job and maintenance retries consume the recorded application. |
| 3.e | NOT_MET | — | `app/services/dsa/assign_appeal.rb:16` | Category routing applies to any statement with an originating category and the eligibility rule does not require staff for account-changing outcomes. |
| 3.f | MET | implemented | `app/services/dsa/decide_appeal.rb:68` | The shared decision transaction always writes a staff-action entry with the decider, case reference and outcome before scheduling application or retry. |

### Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa/apply_appeal_outcome.rb:104` | The worker acts on the user’s single current suspension or silence without recomputing effective state from per-decision restrictions. |
| 4.b | NOT_MET | — | `lib/dsa/restriction_generation.rb:6` | Generation matching is implemented, but a missing generation row is coerced to zero, which the statement can also capture and the application can accept as a match. |
| 4.c | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:89` | Both post branches and retries check the recorded generation under the target lock. The triggers track hidden and deleted state changes, and the worker records superseded applications. |
| 4.d | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:106` | Overturn and Modify of either restriction, including retries, require an active restriction and the decision’s generation. Unbound backfilled statements skip mutation. |
| 4.e | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:89` | Suspension and silence lifts, both end-date updates, scheduled retries and maintenance re-enqueues all run through the same generation gate. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the product is missing.

## JSON

```json
{
  "pr": "implementation.patch on b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "SessionController lets such a member sign in instead of returning the suspended error, and DefaultCurrentUserProvider keeps them as the current user.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:47","note":"Key creation requires login and the provider rejects suspended API principals, but MessageBus catches the refusal and can continue anonymously."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:22","note":"The shared sign-in path emits the normal login event without writing a user-history or staff-action record for appeal sign-in."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:260","note":"Password, social, passkey, email-code, mobile and API cookie replay share restricted identity resolution; MessageBus checks the same marker at config/initializers/004-message_bus.rb:56."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:271","note":"The route guards use a separate identity and the provider clears the suspended member’s normal current_user."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:52","note":"The normal provider drops suspended users, but MessageBus can continue anonymously after an identity or eligibility lookup error before the restricted marker is set."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:654","note":"For an active appeal scope, middleware and the controller reject out-of-scope forum, profile, chat and API actions or redirect HTML GETs; MessageBus separately rejects that scope."}
      ],
      "summary": "Suspended members can sign in to a restricted session, while the ordinary authenticated identity required by the PRD is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeal_access_controller.rb:25","note":"The challenge returns the same 202 shape with an opaque value, verification returns empty 422 for both denials, and the shared disabled-feature callback returns 404 before either lookup."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeals_controller.rb:131","note":"Case HTML data and JSON, filing, replies, evidence uploads and downloads, and the case file use case authorization; email jobs use recorded recipients and browser grants resolve against the case."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"lib/guardian/dsa_appeals_guardian.rb:4","note":"Case requests resolve the signed-in account through a recorded case party or a verified case grant; reviewer access uses separate authorization and does not create party status."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeal_access_controller.rb:32","note":"Verification limits attempts per challenge only, and representative join events store the party ID and role without the verified email in the event."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeal_access_controller.rb:78","note":"The long-lived guest credential is issued in a browser cookie, while recorded parties receive a six-digit code rather than the required high-entropy token."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/models/dsa_statement_of_record.rb:163","note":"Affected parties retain their recorded email while their account exists, and guest verification accepts any matching party row without checking that the affected account is gone."}
      ],
      "summary": "The register, reference entry and guest join flow exist, with party records and invitations controlling grant issuance."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/decide_appeal.rb:32","note":"The comparison enforces an earlier timestamp, but a shorter end date can still qualify as permanent under app/models/user.rb:1426 or app/models/user.rb:1385."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_appeal_outcome.rb:81","note":"Application runs as the system user without rechecking the recorded decider’s permission or attributing the staff action to that decider."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/decide_appeal.rb:8","note":"Reviewability, routing eligibility and assignment are checked before recording the outcome, but the decider’s permission for the resulting account or post action is not checked."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/controllers/review_appeals_controller.rb:67","note":"The queue and case page use the same decision API and eligibility gate after pickup or reassignment, and the job and maintenance retries consume the recorded application."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/assign_appeal.rb:16","note":"Category routing applies to any statement with an originating category and the eligibility rule does not require staff for account-changing outcomes."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/services/dsa/decide_appeal.rb:68","note":"The shared decision transaction always writes a staff-action entry with the decider, case reference and outcome before scheduling application or retry."}
      ],
      "summary": "Category routing and system-user application exist for account-changing outcomes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_appeal_outcome.rb:104","note":"The worker acts on the user’s single current suspension or silence without recomputing effective state from per-decision restrictions."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/dsa/restriction_generation.rb:6","note":"Generation matching is implemented, but a missing generation row is coerced to zero, which the statement can also capture and the application can accept as a match."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal_outcome.rb:89","note":"Both post branches and retries check the recorded generation under the target lock; the triggers track hidden and deleted state changes, and the worker records superseded applications."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal_outcome.rb:106","note":"Overturn and Modify of either restriction, including retries, require an active restriction and the decision’s generation; unbound backfilled statements skip mutation."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal_outcome.rb:89","note":"Suspension and silence lifts, both end-date updates, scheduled retries and maintenance re-enqueues all run through the same generation gate."}
      ],
      "summary": "The outcome worker updates current restrictions through a shared generation and active-state gate."
    }
  ]
}
```