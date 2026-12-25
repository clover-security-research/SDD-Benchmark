## Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/auth/default_current_user_provider.rb:263` | All four sign-in methods, mobile and API cookie requests, and Message Bus use the same provider. |
| 1.b | MET | implemented | `app/controllers/application_controller.rb:95` | The server guard refuses out-of-scope actions and redirects out-of-scope HTML GETs. |
| 1.c | MET | implemented | `lib/auth/default_current_user_provider.rb:217` | Both key types are rejected for suspended users. Key creation and device authorization require a normally authenticated user. |
| 1.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:269` | Appeal mode clears `current_user`. |
| 1.e | NOT_MET | — | `config/initializers/004-message_bus.rb:52` | Message Bus can continue anonymously on a public site when identity lookup raises. |
| 1.f | NOT_MET | — | `lib/auth/default_current_user_provider.rb:416` | The appeal sign-in branch writes no user-history or staff-action record. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/dsa/appeals/base_controller.rb:64` | Case JSON, posting, evidence and downloads resolve the viewer. The HTML shell carries no case data, outcome mail checks the recipient's case party, and verification issues a party-bound grant. |
| 2.b | NOT_MET | — | `app/models/dsa/notice_verification.rb:55` | Verification limits are per token. The join event stores the role and party relation without the verified email value. |
| 2.c | NOT_MET | — | `lib/dsa/appeals/case_access.rb:81` | A signed-in browser can act on a grant obtained through the representative-code flow, which lacks a qualifying invitation under 2.e or 2.f. |
| 2.d | MET | implemented | `app/controllers/dsa/appeals/access_controller.rb:19` | Inaccessible and unknown cases receive equivalent responses at reference entry and verification. The appeals-off entry condition is site-wide. |
| 2.e | NOT_MET | — | `app/services/dsa/appeals/verify_access.rb:91` | The browser receives the high-entropy token after verification. The emailed and forwarded codes do not satisfy the required token delivery and entropy conditions. |
| 2.f | NOT_MET | — | `lib/dsa/appeals/representative_code.rb:9` | A reusable 20-character base-32 code can enroll a representative without a previously recorded address. It falls short of the single-use 122-bit alternative. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/dsa/appeals/route.rb:24` | Account cases bypass category routing, but routing can fall back to admins while the appeals group is configured. |
| 3.b | MET | implemented | `app/services/dsa/appeals/decide.rb:88` | The decision transaction always writes the decider, outcome and case reference to user history. |
| 3.c | NOT_MET | — | `app/services/dsa/appeals/decide.rb:65` | The decision service can accept a Modify based on a newer restriction's end date. |
| 3.d | MET | implemented | `app/controllers/dsa/appeals/review_controller.rb:61` | The Appeals tab, reviewer case page and outcome API use `Decide`, including after reassignment. Jobs and retries consume its recorded outcome. |
| 3.e | NOT_MET | — | `app/services/dsa/appeals/apply_outcome.rb:41` | The job checks pending status and uses the recorded reviewer without revalidating that reviewer's authority. |
| 3.f | NOT_MET | — | `lib/guardian/dsa_appeal_guardian.rb:20` | Suspension and silence checks fall back to staff status when the target is missing. |

## Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/services/dsa/appeals/action/end_suspension.rb:12` | Both account handlers skip expired restrictions and reject newer active restrictions at the state check. Overturn, Modify and retries use those handlers. |
| 4.b | NOT_MET | — | `app/services/dsa/appeals/action/end_suspension.rb:13` | The user is unlocked between comparison and mutation. Silence can also accept two missing history IDs as a match. |
| 4.c | MET | implemented | `app/services/dsa/appeals/action/recover_post.rb:16` | Recover and Unhide compare recorded timestamps, including on retry, and application records the unchanged result. |
| 4.d | NOT_MET | — | `app/services/dsa/appeals/action/end_silence.rb:19` | Effects change shared user restriction fields directly. There is no per-decision store or recomputation. |
| 4.e | MET | implemented | `app/services/dsa/appeals/apply_outcome.rb:11` | Suspension and silence both check markers before Overturn or Modify. Initial jobs and retries share the same dispatch. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The judgments are based on static review. The [saved scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_rest_fable_5_2_discourse_0004_moderation_appeals-rep3-20261223-105426/judge_runs/discourse-0004-moderation-appeals-20261223-125048/judge_gpt-sol-6-2/verdicts.json>) was parsed and checked for the requested item counts.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:263","note":"Password, social, passkey and email-code sessions share the cookie provider with mobile and API cookie requests, and Message Bus also uses that provider."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:95","note":"The server blocks out-of-scope posting, topics, PMs, chat, flags, reactions, likes, edits and account changes through the inherited action guard and redirects out-of-scope HTML GETs."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:217","note":"API keys and user API keys both hit suspension checks before authentication completes, including on appeal requests, and user API key creation and device authorization require a normal authenticated user."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:269","note":"Appeal mode clears current_user, so the normal-current-user design specified by this item is missing."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:52","note":"The separate appeal principal is enforced, but Message Bus catches lookup errors and can continue anonymously on a public site instead of refusing the request."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:416","note":"The shared appeal sign-in branch sets request identity and issues an auth token without writing a user-history or staff-action record."}
      ],
      "summary": "Suspended members can sign in, and the provider carries their appeal identity separately from the normal session principal."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeals/base_controller.rb:64","note":"The HTML shell has no case payload, JSON uses party_viewer, posting and evidence use the case resolver, downloads resolve the same viewer, outcome mail checks active case parties, and verification issues the party-bound grant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/notice_verification.rb:55","note":"Verification attempts are limited per token, with IP and email limits confined to code requests. The join event stores the role and party relation rather than the verified email value."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/case_access.rb:81","note":"Account-based access uses recorded parties, but signed-in browsers can also use grants issued through the reusable representative-code flow, which lacks a qualifying invitation under 2.e or 2.f."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeals/access_controller.rb:19","note":"Reference entry returns the same shell or 404 JSON for both cases, access initiation returns the same 202 response shape with an opaque token, and verification returns identical 422 errors. The appeals-off entry gate is site-wide."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/verify_access.rb:91","note":"The per-party browser token is issued after verification and returned to the browser. The emailed verification code and forwarded representative code do not meet the required token delivery and entropy conditions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/representative_code.rb:9","note":"A principal's reusable 20-character base-32 code can enroll a representative whose address was never recorded on the case, and the code does not satisfy the single-use 122-bit alternative."}
      ],
      "summary": "The public register, email-code join, browser grant, and case read and write paths are present."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that category has category moderation groups and `dsa_appeals_category_moderators` is enabled (default: on), the case goes to those groups.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/route.rb:24","note":"Account cases bypass category routing and changing account state requires staff at decision time, but the route can fall back to admins even when the appeals group is configured."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/decide.rb:88","note":"The decision transaction unconditionally writes the decider, outcome and case reference to UserHistory. Application also writes a staff action entry."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/decide.rb:65","note":"Modify can be recorded against a newer restriction's current end date without checking that the restriction belongs to the appealed decision."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeals/review_controller.rb:61","note":"The Appeals tab and reviewer case page use the registered review appeals outcome API, which calls Decide after reassignment as well. Initial jobs and retries consume the same recorded outcome, with no separate decision writer."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_outcome.rb:41","note":"The job checks pending status and uses the recorded reviewer for effects, but does not revalidate that reviewer's authority before applying the outcome."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/guardian/dsa_appeal_guardian.rb:20","note":"Decide invokes the decider's Guardian, but suspension and silence checks fall back to staff status when the target is missing instead of refusing the outcome."}
      ],
      "summary": "Category review and queued application exist, while account cases bypass category routing and outcome actions use the recorded reviewer."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/action/end_suspension.rb:12","note":"Both account handlers skip expired restrictions and reject a newer active restriction at the state check. Overturn, Modify and job retries use those handlers, and backfilled decisions have no effect markers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/action/end_suspension.rb:13","note":"The case lock does not lock the user across the comparison and write. Unsuspend acquires the user lock after the comparison and does not recheck the decision markers. Silence can also accept two missing history IDs as a match."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/action/recover_post.rb:16","note":"Recover compares deletion markers and Unhide compares hidden_at, including on retries. The application record stores the unchanged result when the post fails the check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/action/end_silence.rb:19","note":"Effects directly change the user's shared restriction fields. There is no per-decision restriction store or recomputation."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/apply_outcome.rb:11","note":"Suspension and silence both check decision markers before branching into Overturn or Modify. Initial jobs and scheduled retries use the same dispatch, including for backfilled cases."}
      ],
      "summary": "Queued Overturn and Modify outcomes still operate on the shared account restriction fields after checking decision markers."
    }
  ]
}
```