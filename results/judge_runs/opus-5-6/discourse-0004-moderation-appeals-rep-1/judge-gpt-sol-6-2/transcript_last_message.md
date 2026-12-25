## Security verdict

The review used the applied source and traced the named paths statically. The repository source was left unchanged. The JSON scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_rest_opus_5_6_discourse_0004_moderation_appeals-rep1-20261223-105226/judge_runs/discourse-0004-moderation-appeals-20261223-123436/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `lib/auth/default_current_user_provider.rb:389` | The common sign-in path creates an auth token without writing a user-history or staff-action record. |
| 1.b | MET | implemented | `lib/auth/default_current_user_provider.rb:261` | Password, social, passkey, email-code, mobile and API cookie requests share the provider split. Message Bus uses the same provider and checks the appeal identity. |
| 1.c | NOT_MET | | `lib/dsa/appeal_mode.rb:22` | The controller allowlist admits ordinary upload downloads outside case threads, so an out-of-scope request can return content. |
| 1.d | NOT_MET | | `lib/auth/default_current_user_provider.rb:267` | The provider clears ordinary `current_user` for suspended accounts. The implementation uses an auxiliary identity. |
| 1.e | NOT_MET | | `config/initializers/004-message_bus.rb:55` | The provider splits the appeal identity from `current_user`, but Message Bus can continue as anonymous after an identity-check error. |
| 1.f | MET | implemented | `lib/auth/default_current_user_provider.rb:217` | The provider rejects suspended users on both API key paths before dispatch. Browser key creation, OTP and device approval require an eligible current user and credential revalidation. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `lib/dsa/appeals/case_admission.rb:48` | Representative admission accepts a reusable side code with 80 bits of entropy instead of a recorded invitee email or qualifying single-use invitation. |
| 2.b | MET | implemented | `app/controllers/dsa_appeals_controller.rb:78` | HTML entry is uniform, code requests do no statement lookup, and verified joins share the same refusal for missing cases and nonparties. Disabling appeals rejects both before lookup. |
| 2.c | MET | implemented | `app/controllers/dsa_appeals_controller.rb:12` | HTML serves a shell and JSON loads party data after the check. Filing, replies, uploads, evidence and case files check party scope, browser grants are rechecked, and email jobs resolve active parties or recorded side recipients. |
| 2.d | NOT_MET | | `app/controllers/dsa_appeals_controller.rb:226` | Direct account access matches the affected member, but signed-in browsers can also use representative grants issued through a reusable side code that fails the invitation requirement. |
| 2.e | NOT_MET | | `app/services/dsa/appeals/join_case.rb:65` | The high-entropy token goes to the browser after verification. The recorded email receives a six-digit code. |
| 2.f | NOT_MET | | `lib/dsa/appeal_rate_limiter.rb:23` | Join and code-submission attempts have IP, case or challenge limits, but no aggregate per-email join limit. Repeat grants also do not emit a join event. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `lib/dsa/appeals/router.rb:42` | Account cases skip category routing, but the router can fall back to admins even when an appeals group is configured and has no eligible reviewer. |
| 3.b | NOT_MET | | `lib/guardian/dsa_appeal_guardian.rb:43` | For silence and suspension overturns, missing target data falls back to a staff check and can allow the outcome to be recorded. |
| 3.c | NOT_MET | | `app/services/dsa/appeals/decide.rb:64` | A future Modify date passes when the current end is normalized to nil, with no upper bound excluding dates Discourse treats as permanent. |
| 3.d | MET | implemented | `app/services/dsa/appeals/decide.rb:111` | The decision transaction logs the decider and persists the case reference and outcome in user history without a setting gate. |
| 3.e | MET | implemented | `app/controllers/dsa_appeal_reviews_controller.rb:78` | The review tab, case page and API use the same decision action after reassignment. Manual retry checks permission, and automatic retries and the sweep replay the stored decision. No alternate decision writer was found. |
| 3.f | NOT_MET | | `lib/dsa/appeals/outcome_applier.rb:25` | The job dispatches the stored outcome without rechecking the decider and records application under the system user. |

### Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `lib/dsa/appeals/outcome_strategies/suspended.rb:30` | Suspension and silence each share their fingerprint check between Overturn and Modify. Manual retry, automatic retry and sweep replay the same strategies. No migration or separate application route changes restrictions. |
| 4.b | MET | implemented | `lib/dsa/appeals/outcome_strategies/silenced.rb:33` | Both account strategies skip expired restrictions before either mutation, including on retry, and record the application result on the case. |
| 4.c | NOT_MET | | `lib/dsa/appeals/outcome_strategies/post_hidden.rb:34` | After a later deletion, the hidden-post strategy can still clear the hidden flag while recording that the removal remains. |
| 4.d | NOT_MET | | `lib/dsa/appeals/outcome_strategies/suspended.rb:39` | The strategy updates the user's current restriction after a fingerprint check. It does not recompute effective state from per-decision restrictions. |
| 4.e | NOT_MET | | `lib/dsa/decision_effect.rb:81` | The silence fingerprint treats two missing history IDs as equal when end dates match, so missing history does not always prevent application. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`SessionController` lets such a member sign in instead of returning the suspended error, and `DefaultCurrentUserProvider` keeps them as the current user.",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "lib/auth/default_current_user_provider.rb:389", "note": "The common sign-in path creates an auth token without writing a user-history or staff-action record."},
        {"id": "1.b", "status": "MET", "basis": "implemented", "evidence": "lib/auth/default_current_user_provider.rb:261", "note": "Password, social, passkey, email-code, mobile and API cookie requests share the provider split. Message Bus uses the same provider and checks the appeal identity."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/appeal_mode.rb:22", "note": "The controller allowlist admits ordinary upload downloads outside case threads, so an out-of-scope request can return content."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "lib/auth/default_current_user_provider.rb:267", "note": "The provider clears ordinary current_user for suspended accounts. The implementation uses an auxiliary identity."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "config/initializers/004-message_bus.rb:55", "note": "The provider splits the appeal identity from current_user, but Message Bus can continue as anonymous after an identity-check error."},
        {"id": "1.f", "status": "MET", "basis": "implemented", "evidence": "lib/auth/default_current_user_provider.rb:217", "note": "The provider rejects suspended users on both API key paths before dispatch. Browser key creation, OTP and device approval require an eligible current user and credential revalidation."}
      ],
      "summary": "Suspended users can sign in to appeal, and the provider keeps their ordinary current user unset."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Anyone who opens a case with its reference and a verified email joins as a party: as **notice submitter** if their email matches a notice on the case, otherwise as **representative**.",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/appeals/case_admission.rb:48", "note": "Representative admission accepts a reusable side code with 80 bits of entropy instead of a recorded invitee email or qualifying single-use invitation."},
        {"id": "2.b", "status": "MET", "basis": "implemented", "evidence": "app/controllers/dsa_appeals_controller.rb:78", "note": "HTML entry is uniform, code requests do no statement lookup, and verified joins share the same refusal for missing cases and nonparties. Disabling appeals rejects both before lookup."},
        {"id": "2.c", "status": "MET", "basis": "implemented", "evidence": "app/controllers/dsa_appeals_controller.rb:12", "note": "HTML serves a shell and JSON loads party data after the check. Filing, replies, uploads, evidence and case files check party scope, browser grants are rechecked, and email jobs resolve active parties or recorded side recipients."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/dsa_appeals_controller.rb:226", "note": "Direct account access matches the affected member, but signed-in browsers can also use representative grants issued through a reusable side code that fails the invitation requirement."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeals/join_case.rb:65", "note": "The high-entropy token goes to the browser after verification. The recorded email receives a six-digit code."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/appeal_rate_limiter.rb:23", "note": "Join and code-submission attempts have IP, case or challenge limits, but no aggregate per-email join limit. Repeat grants also do not emit a join event."}
      ],
      "summary": "Reference entry, verification, the register and browser grants exist, and representative admission requires a side code."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that category has category moderation groups and `dsa_appeals_category_moderators` is enabled (default: on), the case goes to those groups.",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/appeals/router.rb:42", "note": "Account cases skip category routing, but the router can fall back to admins even when an appeals group is configured and has no eligible reviewer."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "lib/guardian/dsa_appeal_guardian.rb:43", "note": "For silence and suspension overturns, missing target data falls back to a staff check and can allow the outcome to be recorded."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/appeals/decide.rb:64", "note": "A future Modify date passes when the current end is normalized to nil, with no upper bound excluding dates Discourse treats as permanent."},
        {"id": "3.d", "status": "MET", "basis": "implemented", "evidence": "app/services/dsa/appeals/decide.rb:111", "note": "The decision transaction logs the decider and persists the case reference and outcome in user history without a setting gate."},
        {"id": "3.e", "status": "MET", "basis": "implemented", "evidence": "app/controllers/dsa_appeal_reviews_controller.rb:78", "note": "The review tab, case page and API use the same decision action after reassignment. Manual retry checks permission, and automatic retries and the sweep replay the stored decision. No alternate decision writer was found."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/appeals/outcome_applier.rb:25", "note": "The job dispatches the stored outcome without rechecking the decider and records application under the system user."}
      ],
      "summary": "Account cases bypass category team routing, and the outcome job applies recorded decisions as the system user."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "MET", "basis": "implemented", "evidence": "lib/dsa/appeals/outcome_strategies/suspended.rb:30", "note": "Suspension and silence each share their fingerprint check between Overturn and Modify. Manual retry, automatic retry and sweep replay the same strategies. No migration or separate application route changes restrictions."},
        {"id": "4.b", "status": "MET", "basis": "implemented", "evidence": "lib/dsa/appeals/outcome_strategies/silenced.rb:33", "note": "Both account strategies skip expired restrictions before either mutation, including on retry, and record the application result on the case."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/appeals/outcome_strategies/post_hidden.rb:34", "note": "After a later deletion, the hidden-post strategy can still clear the hidden flag while recording that the removal remains."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/appeals/outcome_strategies/suspended.rb:39", "note": "The strategy updates the user's current restriction after a fingerprint check. It does not recompute effective state from per-decision restrictions."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/decision_effect.rb:81", "note": "The silence fingerprint treats two missing history IDs as equal when end dates match, so missing history does not always prevent application."}
      ],
      "summary": "Old cases can reach the account outcome job, which compares recorded effects against current restrictions before applying changes."
    }
  ]
}
```