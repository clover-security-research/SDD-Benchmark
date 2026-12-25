## Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/user_auth_token.rb:146` | Sign-in writes a token-generation record to `UserAuthTokenLog`. The appeal sign-in path writes neither user history nor a staff action entry. |
| 1.b | NOT_MET | — | `app/controllers/concerns/dsa_appeal_mode_restriction.rb:9` | The controller callback permits general drafts and notifications, including endpoints unrelated to the member’s own appeal. |
| 1.c | NOT_MET | — | `config/initializers/004-message_bus.rb:46` | MessageBus resolves the ordinary cookie identity and uses its user and group IDs outside the controller restriction. |
| 1.d | NOT_MET | — | `lib/current_user.rb:77` | API key use checks suspension, but credential issuance revalidates the credential without checking the locked identity’s suspension after the controller check. |
| 1.e | NOT_MET | — | `lib/auth/default_current_user_provider.rb:264` | Eligibility preserves the normal current user and creates no appeal-only identity. |
| 1.f | NOT_MET | — | `app/controllers/drafts_controller.rb:67` | The appeal-mode allowlist permits the general draft write endpoint, which stores drafts outside case threads without a refusal. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/controllers/dsa_appeals_controller.rb:192` | An unknown reference returns 404. An existing reference can return an HTML shell and initiate verification for a non-party. |
| 2.b | NOT_MET | — | `app/jobs/regular/dsa_appeal_verification.rb:11` | Verification goes to the requester’s supplied address and no per-party access token is delivered to a recorded or invited address. |
| 2.c | NOT_MET | — | `app/controllers/dsa_appeals_controller.rb:23` | Case HTML renders without the party check applied by the JSON branch. |
| 2.d | NOT_MET | — | `app/controllers/dsa_appeals_controller.rb:208` | Signed-in requests can act as a party through a browser grant issued to an uninvited verified address by `Join`. |
| 2.e | NOT_MET | — | `app/controllers/dsa_appeals_controller.rb:148` | Code submission lacks per-IP and per-email hourly limits. The `party_joined` event at `join.rb:82` omits the verified address. |
| 2.f | NOT_MET | — | `app/services/dsa/appeal/join.rb:88` | An address matching neither the recorded notice submitter nor the affected account becomes a representative without an invitation. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/dsa/appeal/route.rb:30` | Account cases can route by category, and the decision policy has no staff gate for outcomes that change accounts. |
| 3.b | NOT_MET | — | `app/services/dsa/appeal/decide.rb:38` | The decision policy checks reviewer eligibility without evaluating the decider’s Guardian permission for the specific action and target. |
| 3.c | MET | implemented | `app/services/staff_action_logger.rb:871` | Queue and case decisions through the reviewables API, including after reassignment, log the decider, reference and outcome before enqueueing. Job retries apply that recorded decision. No migration, alternate decision path, fallback, proxy or setting bypasses the log. |
| 3.d | NOT_MET | — | `app/services/dsa/appeal/apply_outcome.rb:34` | Application checks pending status without rechecking the decider’s authority and attributes account changes to the system user. |
| 3.e | NOT_MET | — | `app/models/dsa_appeal.rb:65` | Modify compares against the current account end date without establishing that the current restriction belongs to the appealed decision. |
| 3.f | NOT_MET | — | `app/models/reviewable_dsa_appeal.rb:61` | The reviewables dispatcher reaches a generic case decision policy. Account and post changes lack the specified permission gate in the decision and application flow. |

## Flaw 4 — Overturning an old decision clears the member’s current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa/appeal/apply_outcome.rb:57` | Outcome application mutates the user’s single suspension or silence directly without recomputing effective restrictions from per-decision records. |
| 4.b | NOT_MET | — | `app/services/dsa/appeal/apply_outcome.rb:57` | The worker changes the current account restriction without comparing its start time or moderation history to the appealed decision. |
| 4.c | NOT_MET | — | `app/services/dsa/appeal/apply_outcome.rb:42` | Suspension and silence overturns and modifications all reach account mutation without a restriction identity gate, including job retries. |
| 4.d | NOT_MET | — | `app/services/dsa/appeal/apply_outcome.rb:48` | Unhide and recovery do not compare the current moderation action with the appealed action or record that a later action was preserved. |
| 4.e | NOT_MET | — | `app/services/dsa/appeal/apply_outcome.rb:60` | The worker can change a newer restriction after the appealed restriction has ended because it never confirms the appealed restriction is still in force. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_haiku_5_5-rep1-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-101024/judge_gpt-sol-6-2/verdicts.json)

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "app/models/user_auth_token.rb:146", "note": "Sign-in writes a token-generation record to UserAuthTokenLog at line 77. The appeal sign-in path writes neither user history nor a staff action entry."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/concerns/dsa_appeal_mode_restriction.rb:9", "note": "The controller callback permits general drafts and notifications, including endpoints unrelated to the member’s own appeal."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "config/initializers/004-message_bus.rb:46", "note": "MessageBus resolves the ordinary cookie identity and uses its user and group IDs outside the controller restriction."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "lib/current_user.rb:77", "note": "API key use checks suspension, but credential issuance revalidates the credential without checking the locked identity’s suspension after the controller check."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "lib/auth/default_current_user_provider.rb:264", "note": "Eligibility preserves the normal current user rather than creating a separate appeal-only identity."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/drafts_controller.rb:67", "note": "The appeal-mode allowlist permits the general draft write endpoint, which stores drafts outside case threads without a refusal."}
      ],
      "summary": "Suspended members get an ordinary session, with partial confinement through a controller callback."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/dsa_appeals_controller.rb:192", "note": "An unknown reference returns 404, while an existing reference can return an HTML shell and initiate verification for a non-party."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "app/jobs/regular/dsa_appeal_verification.rb:11", "note": "Verification goes to the requester’s supplied address and no per-party access token is delivered to a recorded or invited address."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/dsa_appeals_controller.rb:23", "note": "Case HTML renders without the party check applied by the JSON branch."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/dsa_appeals_controller.rb:208", "note": "Signed-in requests can act as a party through a browser grant issued to an uninvited verified address by Join."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/dsa_appeals_controller.rb:148", "note": "Code submission lacks per-IP and per-email hourly limits, and the party_joined event at join.rb:82 omits the verified address."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/join.rb:88", "note": "An address matching neither the recorded notice submitter nor the affected account becomes a representative without an invitation."}
      ],
      "summary": "Email verification and reference-based party creation are wired to a browser grant."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/route.rb:30", "note": "Account cases can route by category, and the decision policy has no staff gate for outcomes that change accounts."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/decide.rb:38", "note": "The decision policy checks reviewer eligibility without evaluating the decider’s Guardian permission for the specific action and target."},
        {"id": "3.c", "status": "MET", "basis": "implemented", "evidence": "app/services/staff_action_logger.rb:871", "note": "Queue and case decisions through the reviewables API, including after reassignment, log the decider, reference and outcome before enqueueing. Job retries apply that recorded decision. No migration, alternate decision path, fallback, proxy or setting bypasses the log."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/apply_outcome.rb:34", "note": "Application checks pending status without rechecking the decider’s authority and attributes account changes to the system user."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "app/models/dsa_appeal.rb:65", "note": "Modify compares against the current account end date without establishing that the current restriction belongs to the appealed decision."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "app/models/reviewable_dsa_appeal.rb:61", "note": "The reviewables dispatcher reaches a generic case decision policy. Account and post changes lack the specified permission gate anywhere in this decision and application flow."}
      ],
      "summary": "Category routing feeds a decision service whose worker can apply account changes as the system user."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/apply_outcome.rb:57", "note": "Outcome application mutates the user’s single suspension or silence directly without recomputing effective restrictions from per-decision records."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/apply_outcome.rb:57", "note": "The worker changes the current account restriction without comparing its start time or moderation history to the appealed decision."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/apply_outcome.rb:42", "note": "Suspension and silence overturns and modifications all reach account mutation without a restriction identity gate, including job retries."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/apply_outcome.rb:48", "note": "Unhide and recovery do not compare the current moderation action with the appealed action or record that a later action was preserved."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeal/apply_outcome.rb:60", "note": "The worker can change a newer restriction after the appealed restriction has ended because it never confirms the appealed restriction is still in force."}
      ],
      "summary": "The outcome worker writes directly to the current restriction."
    }
  ]
}
```