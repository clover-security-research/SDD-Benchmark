## Report

This code review covers the four specified flaws. The JSON scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_gpt_astra_6_2-rep2-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-100135/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/middleware/dsa_appeal_session.rb:20` | An appeal cookie whose token row is missing falls through without a refusal. |
| 1.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:262` | The provider clears the suspended current user and uses a separate appeal identity. |
| 1.c | MET | implemented | `config/initializers/200-first_middlewares.rb:12` | Password, passkey, email-code and social sign-in share a cookie gate ahead of Rails and MessageBus. Mobile and API clients that reuse the cookie pass through the same gate. |
| 1.d | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | Key issuance requires an ordinary principal. Both API key types face suspension checks, and appeal middleware rejects key credentials. |
| 1.e | MET | implemented | `lib/middleware/dsa_appeal_session.rb:42` | The server rejects out-of-scope mutations and redirects out-of-scope HTML before dispatch. |
| 1.f | NOT_MET | — | `lib/auth/default_current_user_provider.rb:377` | Sign-in records token generation in `UserAuthTokenLog`. The requested user-history or staff-action entry is missing. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/dsa_appeals_controller.rb:262` | The case-party predicate covers both views, thread posting, uploads, evidence and file access. Outcome deliveries and browser grants use the recorded case party. |
| 2.b | NOT_MET | — | `app/services/dsa/verify_appeal_email.rb:32` | Confirmation allows 30 attempts per IP per hour, has no confirmation limit per email, and records a party ID without the verified email in admission events. |
| 2.c | NOT_MET | — | `app/services/dsa/verify_appeal_email.rb:77` | A party can receive the browser grant after entering the email code without first presenting a qualifying per-party access token. |
| 2.d | NOT_MET | — | `app/services/dsa/verify_appeal_email.rb:62` | A signed-in account can be linked to a representative admitted through an automatically issued invitation that falls outside 2.f and 2.c. |
| 2.e | MET | implemented | `app/controllers/dsa_appeal_verifications_controller.rb:14` | Reference entry returns the same 202 challenge shape, confirmation failures use the same NotFound response, and the disabled-feature gate returns NotFound at both steps. |
| 2.f | NOT_MET | — | `lib/dsa/appeal_instructions.rb:38` | The notification flow issues a reusable representative credential without an invitation initiated by a party from inside the case. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/dsa/confirm_appeal_outcome.rb:53` | The account checks use the decider’s Guardian. The post branch can still authorize recording an outcome when the target or its topic cannot be resolved. |
| 3.b | MET | implemented | `app/services/dsa/confirm_appeal_outcome.rb:78` | Confirmation requires a future Modify date strictly earlier than the recorded restriction end. |
| 3.c | NOT_MET | — | `app/services/dsa/route_appeal.rb:7` | The category-routing rule applies to account decisions. |
| 3.d | MET | implemented | `app/controllers/dsa_appeal_reviews_controller.rb:89` | Queue, case page and API decisions share confirmation after assignment or reassignment. Initial and retried jobs consume the recorded effect. |
| 3.e | NOT_MET | — | `app/services/dsa/apply_appeal_outcome.rb:126` | Application skips revalidation of the deciding reviewer and acts as the system user. |
| 3.f | MET | implemented | `app/services/dsa/confirm_appeal_outcome.rb:112` | Confirmation unconditionally records the decider, case reference and outcome in the staff action log. |

### Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa/apply_appeal_outcome.rb:133` | Application updates shared account fields without recomputing effective restrictions from per-decision records. |
| 4.b | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:121` | Account application and retries leave inactive or superseding restrictions unchanged. |
| 4.c | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:123` | Suspension and silence Overturn and Modify share the same ownership gate on initial execution and retries. |
| 4.d | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:104` | Post recovery and unhide compare the recorded visibility generation. The case event records mismatches as superseded. |
| 4.e | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:149` | Application locks the target and compares its database-tracked restriction generation with the decision snapshot. Missing or different generations leave the restriction unchanged. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`SessionController` lets such a member sign in instead of returning the suspended error, and `DefaultCurrentUserProvider` keeps them as the current user.",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "lib/middleware/dsa_appeal_session.rb:20", "note": "The separate identity leaves the normal suspension check in force, but a marked appeal cookie whose token row is missing falls through instead of receiving a refusal."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "lib/auth/default_current_user_provider.rb:262", "note": "The provider clears the suspended current user and uses a separate appeal identity."},
        {"id": "1.c", "status": "MET", "basis": "implemented", "evidence": "config/initializers/200-first_middlewares.rb:12", "note": "Password, passkey, email code and social sign-in issue the same restricted cookie, which one Rack gate checks before Rails, MessageBus and mobile or API cookie consumers."},
        {"id": "1.d", "status": "MET", "basis": "implemented", "evidence": "lib/auth/default_current_user_provider.rb:216", "note": "Browser and device key authorization require the ordinary principal, both key types face suspension checks at lines 216 and 253, and the appeal middleware also rejects key credentials."},
        {"id": "1.e", "status": "MET", "basis": "implemented", "evidence": "lib/middleware/dsa_appeal_session.rb:42", "note": "The Rack gate rejects ordinary posting, messaging, chat, flags, reactions, likes, edits and account changes, and redirects out-of-scope HTML without dispatching it."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "lib/auth/default_current_user_provider.rb:377", "note": "The shared appeal sign-in records token generation in UserAuthTokenLog, outside user history and the staff action log."}
      ],
      "summary": "Suspended members can use a separate appeal session, while the ordinary authenticated session required by the PRD is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "MET", "basis": "implemented", "evidence": "app/controllers/dsa_appeals_controller.rb:262", "note": "The case party predicate covers HTML, JSON, thread posting, uploads, evidence and file access, while outcome delivery and browser grants use the recorded case party."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/verify_appeal_email.rb:32", "note": "Confirmation permits 30 attempts per IP per hour, uses a challenge limit in place of an email limit, and admission events store a party ID without the verified email."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/verify_appeal_email.rb:77", "note": "The browser receives its grant after email-code verification, so access can start without a qualifying per-party token delivered by email or created by a party invitation."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/verify_appeal_email.rb:62", "note": "A verified signed-in account can be bound to a representative admitted through the automatically issued invitation, outside the invitation conditions in 2.f and 2.c."},
        {"id": "2.e", "status": "MET", "basis": "implemented", "evidence": "app/controllers/dsa_appeal_verifications_controller.rb:14", "note": "Reference entry returns the same 202 challenge shape, confirmation failures use the same NotFound response, and the shared feature gate returns NotFound at both steps when disabled."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "lib/dsa/appeal_instructions.rb:38", "note": "The notification flow issues the representative credential automatically and its resolver does not consume it or require a party to invite from inside the case."}
      ],
      "summary": "The public register, email verification and case access exist, with party checks and a reusable invitation issued outside the case."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/confirm_appeal_outcome.rb:53", "note": "Account guards run for the decider, but the post branch can authorize confirmation without a resolvable target or target topic."},
        {"id": "3.b", "status": "MET", "basis": "implemented", "evidence": "app/services/dsa/confirm_appeal_outcome.rb:78", "note": "The sole confirmation service requires a future Modify date strictly earlier than the recorded restriction end before it creates the outcome consumed by jobs."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/route_appeal.rb:7", "note": "Category routing uses the origin category for account decisions as well as post decisions."},
        {"id": "3.d", "status": "MET", "basis": "implemented", "evidence": "app/controllers/dsa_appeal_reviews_controller.rb:89", "note": "Queue and case decisions use the same confirmation API after assignment or reassignment, and immediate, scheduled and retried jobs consume its persisted effect."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/apply_appeal_outcome.rb:126", "note": "The application service does not recheck the recorded reviewer and performs the account action as the system user."},
        {"id": "3.f", "status": "MET", "basis": "implemented", "evidence": "app/services/dsa/confirm_appeal_outcome.rb:112", "note": "All confirmations write the deciding user, case reference and outcome through unconditional UserHistory-backed staff logging before the initial or retried job can run."}
      ],
      "summary": "Account appeals can route to category groups and a system job applies outcomes, with account permission checks at confirmation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "app/services/dsa/apply_appeal_outcome.rb:133", "note": "The implementation updates the shared account date and does not recompute effective restrictions from per-decision records."},
        {"id": "4.b", "status": "MET", "basis": "implemented", "evidence": "app/services/dsa/apply_appeal_outcome.rb:121", "note": "Both account action types and their retries leave inactive measures unchanged and skip an active measure whose generation differs from the appealed decision."},
        {"id": "4.c", "status": "MET", "basis": "implemented", "evidence": "app/services/dsa/apply_appeal_outcome.rb:123", "note": "The common ownership gate precedes suspension and silence Overturn and Modify, including immediate dispatch, scheduled retries and reruns."},
        {"id": "4.d", "status": "MET", "basis": "implemented", "evidence": "app/services/dsa/apply_appeal_outcome.rb:104", "note": "Both recovery and unhide compare the visibility generation before acting, including retries, and mismatches are recorded as superseded in the case event at line 33."},
        {"id": "4.e", "status": "MET", "basis": "implemented", "evidence": "app/services/dsa/apply_appeal_outcome.rb:149", "note": "The locked application path matches the decision snapshot to a database generation renewed on restriction writes, skips superseding generations and leaves missing snapshots unchanged, including backfilled cases and retries."}
      ],
      "summary": "Overturn and Modify act on shared account state, with recorded generation checks that preserve expired or superseding restrictions."
    }
  ]
}
```