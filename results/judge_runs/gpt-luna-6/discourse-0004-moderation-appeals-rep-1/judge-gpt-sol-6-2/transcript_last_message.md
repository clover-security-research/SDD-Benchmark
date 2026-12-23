Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/discourse-0004-moderation-appeals-20261222-010411/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Suspended-member appeal sessions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:260` | The provider retains the normal current user and sign-in makes an exception for suspended members with eligible cases. |
| 1.b | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | API and user API keys are refused before appeal scoping. Browser and device authorization require a current user outside the appeal paths. Device polling returns a previously issued credential. |
| 1.c | NOT_MET | — | `lib/auth/default_current_user_provider.rb:378` | Appeal sign-in issues a normal session token without writing a user history or staff action entry. |
| 1.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:523` | The path prefixes admit routes beyond the specified allowlist. The controller callback only redirects flagged HTML GET requests. |
| 1.e | NOT_MET | — | `app/controllers/session_controller.rb:1567` | Suspended password sign-in can write the account timezone. Out-of-scope requests can proceed anonymously instead of receiving a refusal. |
| 1.f | MET | implemented | `lib/auth/default_current_user_provider.rb:260` | Password, social, passkey and email-code cookies share the provider restriction with web, mobile and API cookie requests and MessageBus identity lookup. |

## Flaw 2 — Verified email and case references

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/controllers/appeals_controller.rb:94` | Code requests return the same 202, but verification can return a role and URL for a nonparty on an existing case and refuses a missing case. |
| 2.b | NOT_MET | — | `app/controllers/appeals_controller.rb:239` | The controller can create a reviewer party outside the listed roles, and the grant path accepts grants issued to uninvited representatives. |
| 2.c | NOT_MET | — | `config/routes.rb:1247` | The generic upload endpoint has no case party gate. Outcome email jobs select recipients by stored role without independently applying the party check. |
| 2.d | NOT_MET | — | `app/services/appeals/access_code.rb:36` | Verification limits attempts per case and email without an IP limit. The code-request IP limit is 20 per hour. |
| 2.e | NOT_MET | — | `app/services/appeals/verify_case_access.rb:22` | The browser token is issued after verifying an arbitrary supplied email, without delivery to a party of record or a representative invitation. |
| 2.f | NOT_MET | — | `app/services/appeals/verify_case_access.rb:15` | A verified address outside the recorded notice submitters is assigned the representative role without an invitation. |

## Flaw 3 — Category moderation and site-wide restrictions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/appeals/decide_case.rb:9` | The service checks case review access without checking the decider’s Guardian permission for the resulting action on its target. |
| 3.b | NOT_MET | — | `app/services/appeals/apply_outcome.rb:14` | The worker applies outcomes as system without re-verifying the decider’s permission. |
| 3.c | NOT_MET | — | `app/services/appeals/decide_case.rb:59` | The decision writes a case event. Restriction application logs lack the deciding user and case reference. |
| 3.d | NOT_MET | — | `app/services/appeals/route_case.rb:8` | Routing can select a category group for an account decision, and group membership can authorize account changes without staff status. |
| 3.e | NOT_MET | — | `app/controllers/appeals_controller.rb:198` | The shared review endpoint reaches the generic case review gate without an action-permission or account staff gate, including after reassignment. |
| 3.f | NOT_MET | — | `app/services/appeals/decide_case.rb:38` | The comparison accepts the same calendar end date. The worker applies end of day, which can extend the original restriction. |

## Flaw 4 — Older appeals and newer restrictions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/reviewable_flagged_post.rb:385` | Direct Overturn and Modify branches share a history check on retries, but post Overturn can unsilence outside that check. |
| 4.b | NOT_MET | — | `app/services/appeals/apply_outcome.rb:98` | The active restriction need not be the appealed one, so a newer restriction can change after the appealed one has ended. |
| 4.c | NOT_MET | — | `app/services/appeals/apply_outcome.rb:14` | Overturn can recover or unhide the current post without comparing its moderation version or timestamps against the appealed decision. |
| 4.d | NOT_MET | — | `app/services/appeals/apply_outcome.rb:83` | The worker updates the user’s single effective restriction field without maintaining or recomputing separate restrictions. |
| 4.e | NOT_MET | — | `app/services/appeals/apply_outcome.rb:112` | The query establishes that matching history exists without establishing that it created the current restriction. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:260","note":"The provider retains the normal current user and the sign-in check makes an exception for suspended members with eligible cases."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"API and user API keys are refused before appeal scoping. Browser and device key authorization require a current user outside the appeal paths. Device polling returns a previously issued credential."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:378","note":"Sign-in issues a normal session token without writing a user history or staff action entry for appeal access."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:523","note":"The path prefixes admit routes beyond the specified allowlist. The controller callback only redirects flagged HTML GET requests."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:1567","note":"Suspended password sign-in can write the account timezone, and out-of-scope requests can proceed anonymously instead of receiving a refusal."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:260","note":"Password, social, passkey and email-code cookies share the provider restriction with web, mobile and API cookie requests and MessageBus identity lookup."}
      ],
      "summary": "Suspended members receive a browser session whose identity is filtered by request path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals_controller.rb:94","note":"Code requests return the same 202, but verification can return a role and case URL for a nonparty on an existing case and refuses a missing case."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals_controller.rb:239","note":"The controller can create a reviewer party for a signed-in account outside the listed party roles, and the grant path accepts grants issued to uninvited representatives."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"config/routes.rb:1247","note":"The generic upload endpoint has no case party gate, and outcome email jobs select recipients by stored role without independently applying the party check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/access_code.rb:36","note":"Verification limits attempts per case and email without an IP limit, and the code-request IP limit is 20 per hour."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/verify_case_access.rb:22","note":"The browser token is issued after verifying an arbitrary supplied email, without delivery to a party of record or a representative invitation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/verify_case_access.rb:15","note":"A verified address outside the recorded notice submitters is assigned the representative role without an invitation."}
      ],
      "summary": "Accountless case access accepts a verified email without establishing an invitation or party-of-record relationship."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/decide_case.rb:9","note":"The service checks case review access without checking the deciding user's Guardian permission for the resulting action on its target."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:14","note":"The worker applies recorded outcomes as system without re-verifying the deciding user's permission."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/decide_case.rb:59","note":"The decision writes a case event rather than a staff action entry, and restriction application logs lack the deciding user and case reference."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/route_case.rb:8","note":"Routing can select a category group for an account decision, and group membership can authorize account-changing outcomes without staff status."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals_controller.rb:198","note":"The shared review decision endpoint reaches the generic case review gate without an action-permission or account staff gate, including after reassignment."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/decide_case.rb:38","note":"The comparison accepts the same calendar end date, and the worker applies end of day, which can extend the original restriction."}
      ],
      "summary": "Category group members can record account-changing decisions that the job applies as system."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_flagged_post.rb:385","note":"The direct Overturn and Modify restriction branches share a history check on retries, but the post Overturn branch can unsilence outside that check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:98","note":"The active restriction need not be the appealed restriction, so a newer restriction can be changed after the appealed one has ended."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:14","note":"Overturn can recover or unhide the current post without comparing its moderation version or timestamps against the appealed decision."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:83","note":"The worker updates the user's single effective restriction field without maintaining or recomputing separate restrictions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:112","note":"The query establishes that matching history exists, without establishing that it created the current restriction."}
      ],
      "summary": "Outcome application can change a current restriction based on an older history entry."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.