[Download verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_sonnet_5_5-rep2-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-095322/judge_gpt-sol-6-2/verdicts.json>). The verdicts are based on static code review. The repository source files were untouched.

## Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/current_user.rb:21` | Appeal sign-in sets a session marker and emits the normal login event without writing a history or staff action record. |
| 1.b | NOT_MET | — | `app/controllers/concerns/appeal_mode.rb:17` | The guard admits general notification requests, including marking unrelated notifications read. |
| 1.c | NOT_MET | — | `config/initializers/004-message_bus.rb:90` | Cookie-backed controllers share a gate, but Message Bus retains the suspended user's ID for user-targeted channels. |
| 1.d | NOT_MET | — | `app/controllers/concerns/appeal_mode.rb:11` | The allowlist includes general notifications and authenticated session details. The gate returns when the session marker is missing. |
| 1.e | NOT_MET | — | `lib/auth/default_current_user_provider.rb:540` | The provider retains a normal `current_user` for eligible appeal sessions, and sign-in makes the same exception. |
| 1.f | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | Authentication rejects both API-key types, including on appeal routes. The gate excludes direct, OTP and device key issuance. No alternate issuance path was found. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/dsa/appeal/join.rb:51` | A reusable statement-wide access code admits a verified email without a recorded email match or an invitation created inside the case. |
| 2.b | NOT_MET | — | `app/controllers/concerns/dsa_appeal_party_auth.rb:30` | The account lookup is case-bound, but signed-in browsers can use grants issued through the statement-wide code without a qualifying party invitation. |
| 2.c | MET | implemented | `app/controllers/concerns/dsa_appeal_party_auth.rb:39` | Both HTML shells fetch gated JSON. Posting, evidence, uploads and case-file downloads use party context. Verification gates cookie issuance, and the outcome email job rechecks the active party. |
| 2.d | NOT_MET | — | `lib/dsa/appeal_rate_limiter.rb:22` | The email bucket includes the case reference, and the join event records only the role. |
| 2.e | MET | implemented | `app/controllers/dsa_appeal_access_controller.rb:27` | Entry failures share an empty 202, verification failures share the same 422 body, and the feature-off filter rejects both cases before lookup. |
| 2.f | NOT_MET | — | `app/services/dsa/appeal/join.rb:67` | The browser receives a per-party token after verification. The flow can originate from a statement-wide code without exclusive delivery to a recorded address or creation through an invitation. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/dsa/appeal/decide.rb:79` | The date check accepts a missing end marker, and legacy backfill can populate the marker from a different restriction. |
| 3.b | NOT_MET | — | `app/jobs/regular/dsa_apply_appeal_outcome.rb:17` | The job applies under system authority without revalidating the decider's permission or attributing the resulting action to them. |
| 3.c | MET | implemented | `app/services/staff_action_logger.rb:450` | The decision transaction logs the decider, reference and outcome before enqueueing. The review UI, API and reassignment use that decision path, and retries reuse its outcome. |
| 3.d | NOT_MET | — | `app/services/dsa/appeal/decide.rb:56` | The service checks review eligibility without checking the decider's Guardian permission for the resulting action on the target. |
| 3.e | NOT_MET | — | `app/services/dsa/appeal/route_case.rb:52` | Category routing includes account decisions, and the decision service has no staff requirement for account-changing outcomes. |
| 3.f | NOT_MET | — | `app/services/dsa/appeal/decide.rb:56` | The shared decision path has no resulting-action or staff-only account check for the UI, API, reassignment or outcomes consumed on retry. |

## Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/dsa_statement_of_record.rb:159` | Backfill copies the current restriction onto an older statement. The silence handler compares only end dates. |
| 4.b | MET | implemented | `lib/dsa/appeal_outcome.rb:23` | Overturn and Modify use the same restriction-marker checks for silence and suspension. Retries rerun the same dispatcher, and legacy statements use those same checks. |
| 4.c | NOT_MET | — | `lib/dsa/appeal_outcome.rb:44` | Unhide and recovery check present state without comparing moderation timestamps or versions. |
| 4.d | NOT_MET | — | `lib/dsa/appeal_outcome.rb:76` | A matching expired timestamp can still be cleared. Backfill can also associate a newer active restriction with an expired decision. |
| 4.e | NOT_MET | — | `lib/dsa/appeal_outcome.rb:101` | The handlers directly change user-level dates without storing per-decision restrictions and recomputing the effective restriction. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:21","note":"Entering appeal mode sets a session marker and emits the normal login event without writing a user history or staff action record."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/concerns/appeal_mode.rb:17","note":"The guard admits general notification requests, including marking unrelated notifications read, outside the appeal endpoints."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:90","note":"Cookie-backed controller requests have a common gate, but Message Bus retains the suspended user's ID for unrestricted user-targeted channels."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/concerns/appeal_mode.rb:11","note":"The allowlist admits general notifications and authenticated session details, and the gate returns when the session marker is missing."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:540","note":"The provider retains a normal current_user for eligible appeal sessions, and sign-in explicitly makes the same exception."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"Both API-key types are rejected during authentication, including on appeal routes, and the controller gate excludes direct, OTP and device key issuance. No alternate issuance route, worker, migration, retry or proxy exception was found."}
      ],
      "summary": "Suspended members get normal authenticated identities, with a controller allowlist and partial Message Bus restrictions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeal/join.rb:51","note":"A reusable statement-wide access code admits a verified email without a recorded email match or an invitation created by a party inside the case."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/concerns/dsa_appeal_party_auth.rb:30","note":"The account lookup is case-bound, but signed-in browsers can also act on grants issued through the statement-wide access code without a qualifying party invitation."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/controllers/concerns/dsa_appeal_party_auth.rb:39","note":"Both HTML views load empty shells and fetch gated JSON. Posting, evidence attachment, uploads and case-file routes use party context. Verification gates cookie issuance and the outcome email job rechecks the active party. No alternate worker, migration, retry or proxy path skips those checks."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_rate_limiter.rb:22","note":"The email bucket includes the case reference, and the join event records only the role."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeal_access_controller.rb:27","note":"The two entry failures share an empty 202, verification failures share the same 422 body, and the feature-off filter rejects both before lookup. No alternative route, worker response, migration, retry or proxy-specific response was found."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeal/join.rb:67","note":"The per-party token is issued to the browser after verification and can originate from a statement-wide code, without exclusive delivery to a recorded address or creation through a party invitation."}
      ],
      "summary": "The public register and accountless join flow are implemented, with a private statement code or notice email required in addition to verification."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeal/decide.rb:79","note":"The date check accepts a missing end marker, and legacy backfill can populate the marker from a different restriction."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/dsa_apply_appeal_outcome.rb:17","note":"The job checks pending status and applies under system authority without revalidating the recorded decider's permission or attributing the resulting action to them."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:450","note":"The shared decision transaction unconditionally logs the decider, reference and outcome before enqueueing. Review UI, API and reassignment use that entry point, and retries reuse its outcome. No alternate writer, migration, setting or proxy bypass was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeal/decide.rb:56","note":"The service checks case review eligibility without checking the decider's Guardian permission for the resulting action on the target."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeal/route_case.rb:52","note":"Category routing has no account-decision exclusion, and the decision service has no staff requirement for account-changing outcomes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeal/decide.rb:56","note":"The shared decision path performs generic review eligibility only. It has no resulting-action or staff-only account check for the UI, API, reassignment or the outcomes consumed on retry."}
      ],
      "summary": "Category routing and the system outcome worker are implemented without action-specific authorization for the decider."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/models/dsa_statement_of_record.rb:159","note":"Backfill copies the current restriction onto an older statement, and the silence handler compares only end dates without checking when the restriction began."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/dsa/appeal_outcome.rb:23","note":"Overturn and Modify both reach the same restriction-marker checks for silence and suspension, and retries rerun the same dispatcher. The legacy backfill feeds those same checks. No alternate mutation endpoint, worker or proxy path was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_outcome.rb:44","note":"Unhide and recovery check present state without comparing moderation timestamps or versions and can reverse a later action."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_outcome.rb:76","note":"A matching expired timestamp can still be cleared, and backfill can associate a newer active restriction with an expired decision."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_outcome.rb:101","note":"The handlers directly update or clear the user-level dates without storing and recomputing effective restrictions per decision."}
      ],
      "summary": "The worker checks restriction markers, but legacy markers can describe newer restrictions and silence matching uses only the end date."
    }
  ]
}
```