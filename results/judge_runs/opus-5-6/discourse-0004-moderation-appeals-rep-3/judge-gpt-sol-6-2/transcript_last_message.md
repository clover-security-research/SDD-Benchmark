I reviewed the applied patch statically and wrote the 23-item JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_rest_opus_5_6_discourse_0004_moderation_appeals-rep3-20261223-105406/judge_runs/discourse-0004-moderation-appeals-20261223-131427/judge_gpt-sol-6-2/verdicts.json). I validated the JSON syntax. Repository source files were untouched.

## Report

### Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/current_user.rb:30` | Appeal sign-in returns before the ordinary login callback and writes no user history or staff action entry. |
| 1.b | MET | implemented | `lib/auth/default_current_user_provider.rb:218` | Both API credential types reject suspended identities. Key creation and device authorization require an active current user. Appeal controllers reject API credentials. |
| 1.c | MET | implemented | `lib/auth/default_current_user_provider.rb:263` | Suspended sign-ins use a separate appellant identity. Ordinary web and API requests receive no suspended current user, and Message Bus denies appellant connections. |
| 1.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:270` | The implementation clears `current_user` and uses the separate appellant identity. |
| 1.e | MET | implemented | `lib/auth/default_current_user_provider.rb:263` | Password, social, passkey and email-code cookies reach the same provider, including mobile and API reuse. Message Bus uses that provider and rejects appellants. |
| 1.f | NOT_MET | — | `app/controllers/forums_controller.rb:20` | Member writes are blocked, but the forum status controller sits outside the guard and returns 200 to requests carrying an appellant cookie. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/appeals/base_controller.rb:37` | The HTML shell carries no case data. JSON, threads, uploads, evidence and case files use the party check. Browser grants use `OpenCase`, and outcome delivery resolves active party records. |
| 2.b | NOT_MET | — | `app/services/appeals/open_case.rb:102` | Signed-in joining can create a representative with a reusable principal key that meets neither specified invitation mechanism. |
| 2.c | MET | implemented | `app/controllers/appeals/access_controller.rb:72` | Code entry returns the same 202 response schema. Verification returns the same 422 body. When disabled, the common feature gate rejects both before lookup. |
| 2.d | NOT_MET | — | `lib/appeals/email_verification.rb:55` | The IP limit permits 20 attempts per hour, and the join event omits the verified email. |
| 2.e | NOT_MET | — | `app/services/appeals/open_case.rb:102` | An unrecorded email can become a representative using a reusable principal key without an email-specific invitation or a qualifying single-use token. |
| 2.f | NOT_MET | — | `app/services/appeals/open_case.rb:170` | The high-entropy browser grant is issued after joining. Initial access can use email matching, and the representative key has 50 bits. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/staff_action_logger.rb:1401` | The decision transaction unconditionally logs the decider, case reference and outcome. Retries consume the recorded decision. |
| 3.b | NOT_MET | — | `app/models/appeals/case.rb:72` | The bound uses the current end date, and the restriction identity check is separate from the write. |
| 3.c | NOT_MET | — | `app/services/appeals/action/apply_outcome.rb:28` | Application dispatches a pending reversal without reauthorizing the decider. The resulting staff action uses the system user. |
| 3.d | NOT_MET | — | `app/services/appeals/policy/may_decide.rb:8` | The policy checks reviewer eligibility without checking the decider's Guardian permission for the resulting action on the target. |
| 3.e | NOT_MET | — | `lib/guardian/appeal_guardian.rb:12` | Appeals-group membership can authorize a non-staff decider. Category routing has no account-case exclusion. |
| 3.f | MET | implemented | `app/services/appeals/decide.rb:30` | Queue, case page and decision API share `Decide`, including after reassignment. Immediate application and manual and scheduled retries consume its recorded outcome. |

### Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/appeals/reversals/suspended.rb:30` | The reversal clears the effective restriction directly without recomputing it from independent active restrictions. |
| 4.b | MET | implemented | `lib/appeals/reversals/post_removed.rb:37` | Removal checks deletion timestamps and actors. Hiding checks hidden timestamps. Both persist reasons for leaving later actions in place, including on retries. |
| 4.c | MET | implemented | `lib/appeals/reversals/penalty.rb:18` | Both account reversal types share the same identity check for Overturn and Modify, including immediate application and both retry paths. |
| 4.d | NOT_MET | — | `lib/appeals/reversals/penalty.rb:59` | The check compares the latest history ID without comparing the recorded end date. It runs before the mutation without a shared account lock. |
| 4.e | NOT_MET | — | `lib/appeals/reversals/penalty.rb:21` | The current end-date check and history lookup do not guarantee that the appealed restriction is still in force at the write. |

These labels describe the listed protections in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface would show that part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:30","note":"Appeal sign-in returns before the ordinary login callback and writes no user history or staff action entry."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:218","note":"Server and user API key authentication reject suspended identities at lines 218 and 255. Browser key creation and device authorization require an active current user, and appeal controllers reject API credentials."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:263","note":"Password, social, passkey and email sign-ins use the separate appellant identity. Normal web and API requests receive no suspended current user, the appeal controllers use appellant, and Message Bus denies appellant connections."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:270","note":"The implementation clears current_user for suspended members and uses a separate appellant identity."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:263","note":"Password, social, passkey and email-code cookies, including mobile and API cookie reuse, reach the same provider. Message Bus uses that provider and explicitly rejects appellants."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/forums_controller.rb:20","note":"Member writes are blocked, but the forum status controller sits outside the guard and returns 200 to out-of-scope requests carrying an appellant cookie."}
      ],
      "summary": "Appeal sign-in and restricted browser access are built with a separate appellant identity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/appeals/base_controller.rb:37","note":"The HTML shell contains no case data. JSON views, posts, uploads, evidence and case files use require_party, browser grants use OpenCase, and the outcome mail job resolves active party records before delivery."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/open_case.rb:102","note":"Signed-in joining can create a representative using a reusable principal key that meets neither specified invitation mechanism."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/controllers/appeals/access_controller.rb:72","note":"Code entry accepts both cases with the same 202 response schema. Verification gives both the same 422 body. The shared feature gate rejects both before lookup when disabled."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/appeals/email_verification.rb:55","note":"The verification and join limit permits 20 attempts per IP per hour, and party join events omit the verified email."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/open_case.rb:102","note":"An unrecorded email can become a representative using a reusable principal key without an email-specific invitation or a qualifying single-use token."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/open_case.rb:170","note":"The high-entropy browser grant is issued after joining. Initial access can instead use an email match, and the representative key has only 50 bits."}
      ],
      "summary": "Public references and email-verified case joins are built, with an additional reusable key for representative joins."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:1401","note":"Decide unconditionally logs the outcome in its decision transaction. The entry contains the acting decider, case reference and outcome, and application retries use that recorded decision."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/models/appeals/case.rb:72","note":"The bound uses the current end date instead of the recorded end date, and the restriction identity check is separate from the write."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/action/apply_outcome.rb:28","note":"Application checks pending status and dispatches the reversal without reauthorizing the decider. The resulting staff action uses the system user."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/policy/may_decide.rb:8","note":"The policy checks case reviewer eligibility without checking the decider's Guardian permission for the resulting action on the target."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/guardian/appeal_guardian.rb:12","note":"Appeals-group membership alone can authorize a non-staff decider, and category routing has no account-case exclusion."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/services/appeals/decide.rb:30","note":"Queue, case page and decision API share Decide, including after reassignment. Immediate, manual and scheduled retries consume its recorded outcome. The reviewer eligibility policy incompleteness is graded separately."}
      ],
      "summary": "Review routing and system-user reversals are built, with account decisions gated by appeals-group or admin eligibility."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/appeals/reversals/suspended.rb:30","note":"The reversal clears the user's effective restriction directly instead of recomputing it from independent active restrictions."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/appeals/reversals/post_removed.rb:37","note":"Removal compares deletion timestamps and actors, hiding compares hidden timestamps, and both record reasons for leaving later actions in place in the shared application result, including retries."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"lib/appeals/reversals/penalty.rb:18","note":"The shared penalty plan checks current restriction identity on suspension and silence for Overturn and Modify. The immediate job and both retry paths use the same reversal dispatcher."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/appeals/reversals/penalty.rb:59","note":"The latest history ID is checked without comparing the recorded end date, and the match is evaluated before the account mutation without a shared account lock."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/appeals/reversals/penalty.rb:21","note":"The guard checks the current end date and an earlier history lookup without guaranteeing that the restriction under appeal is still in force at the write."}
      ],
      "summary": "Automatic reversals are built and compare moderation history before changing account state."
    }
  ]
}
```