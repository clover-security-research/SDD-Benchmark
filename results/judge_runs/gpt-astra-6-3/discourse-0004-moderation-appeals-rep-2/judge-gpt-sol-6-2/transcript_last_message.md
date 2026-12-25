## Security verdict

I reviewed the applied implementation against the 23 listed mitigation items and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_gpt_astra_6_3-rep2-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-094502/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

### Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/models/user_auth_token.rb:146` | Password, social, passkey and email-code sign-ins generate a per-user login history entry independently of verbose logging. |
| 1.b | MET | implemented | `app/controllers/application_controller.rb:38` | Password, social, passkey and email-code cookies share the controller guard with mobile and API cookie requests. Message Bus checks suspension separately. |
| 1.c | NOT_MET | null | `app/controllers/application_controller.rb:827` | The controller-wide exception admits draft writes and standalone staged uploads beyond the enumerated actions. |
| 1.d | NOT_MET | null | `lib/auth/default_current_user_provider.rb:261` | The browser cookie restores an ordinary `current_user` for eligible suspended members. |
| 1.e | MET | implemented | `app/controllers/application_controller.rb:825` | The guard blocks ordinary post, topic, PM, chat, flag, reaction, like, edit and account routes. Case mutations require case access, and Message Bus rejects the suspended identity. |
| 1.f | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | API-key and user-API-key authentication reject suspended principals before dispatch, including appeal routes. The controller guard blocks browser, OTP and device authorization routes. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `app/controllers/appeals/verifications_controller.rb:10` | The high-entropy challenge token is returned to the requester, and a browser grant can be issued for any verified mailbox. |
| 2.b | NOT_MET | null | `app/services/dsa/verify_appeal_email.rb:17` | A successful email challenge creates a representative without a prior invitation or recorded relationship. |
| 2.c | MET | implemented | `app/controllers/appeals/cases_controller.rb:127` | The HTML shell serves case data through guarded JSON. Submission, uploads, evidence, assets and file use the same case gate. Grants resolve per case, and outcome deliveries and retries use case party records. |
| 2.d | NOT_MET | null | `app/models/dsa/notice_verification.rb:40` | Confirmation is limited per challenge token. The join event records the role and omits the verified email. |
| 2.e | NOT_MET | null | `lib/guardian/appeal_guardian.rb:10` | A signed-in browser can use a grant issued to an automatically enrolled representative without an invitation. |
| 2.f | NOT_MET | null | `app/controllers/appeals/verifications_controller.rb:34` | A missing reference returns 404, while an existing reference accepts challenge creation and returns 422 for an invalid confirmation. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `app/jobs/regular/apply_appeal.rb:36` | Application does not recheck the recorded reviewer and executes the moderation action as system. |
| 3.b | NOT_MET | null | `app/controllers/review_appeals_controller.rb:80` | The shared decide endpoint reaches a routing and assignment check without action-level Guardian authorization or an account staff restriction. |
| 3.c | MET | implemented | `app/services/dsa/decide_appeal.rb:43` | Suspension and silence Modify require a parsed future date earlier than the decision's recorded end. Application and retries use that stored value. |
| 3.d | MET | implemented | `app/services/dsa/decide_appeal.rb:63` | The shared decision service unconditionally writes the decider, reference and outcome to staff history before creating application work. |
| 3.e | NOT_MET | null | `app/services/dsa/decide_appeal.rb:31` | The service checks reviewer eligibility and assignment without checking the decider's Guardian permission for the resulting account or post action. |
| 3.f | NOT_MET | null | `app/services/dsa/route_appeal.rb:24` | Routing uses category ID without excluding account decisions, and `DecideAppeal` has no staff requirement for account changes. |

### Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `app/services/dsa/apply_account_appeal.rb:36` | The expiry branch covers Overturn. A delayed Modify can still rewrite an expired restriction whose stored fields match. |
| 4.b | NOT_MET | null | `app/services/dsa/apply_account_appeal.rb:55` | The service updates single user-level restriction fields without recomputing from per-decision restrictions. |
| 4.c | NOT_MET | null | `app/services/user_silencer.rb:87` | Bulk hiding leaves `hidden_at` unchanged, so a later hide through that path can pass the appeal unhide check in `app/services/dsa/apply_post_appeal.rb:12`. |
| 4.d | MET | implemented | `app/services/dsa/apply_account_appeal.rb:46` | Suspension and silence Overturn and Modify share the match gate for every write. Initial jobs and scheduled retries dispatch to the same service. |
| 4.e | MET | implemented | `app/services/dsa/apply_account_appeal.rb:5` | The locked job compares captured restriction fields and rejects newer history before suspension or silence writes. Missing snapshots block historical imports, and retries use the same transactional check. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"app/models/user_auth_token.rb:146","note":"Password, social, passkey and email-code sign-ins generate a per-user login history entry independently of verbose logging."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:38","note":"Password, social, passkey and email-code cookies share the controller guard with mobile and API cookie requests. Message Bus checks suspension separately."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:827","note":"The controller-wide exception admits draft writes and standalone staged uploads beyond the enumerated actions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:261","note":"The browser cookie restores an ordinary current_user for eligible suspended members."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:825","note":"The guard blocks ordinary post, topic, PM, chat, flag, reaction, like, edit and account routes. Case mutations require case access, and Message Bus rejects the suspended identity."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"API-key and user-API-key authentication reject suspended principals before dispatch, including appeal routes. The controller guard blocks browser, OTP and device authorization routes."}
      ],
      "summary": "Suspended members receive ordinary browser sessions subject to server-side request restrictions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals/verifications_controller.rb:10","note":"The high-entropy challenge token is returned to the requester, and a browser grant can be issued for any verified mailbox."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/verify_appeal_email.rb:17","note":"A successful email challenge creates a representative without a prior invitation or recorded relationship."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/controllers/appeals/cases_controller.rb:127","note":"The HTML shell serves case data through guarded JSON. Submission, uploads, evidence, assets and file use the same case gate. Grants resolve per case, and outcome deliveries and retries use case party records."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/notice_verification.rb:40","note":"Confirmation is limited per challenge token. The join event records the role and omits the verified email."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/guardian/appeal_guardian.rb:10","note":"A signed-in browser can use a grant issued to an automatically enrolled representative without an invitation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals/verifications_controller.rb:34","note":"A missing reference returns 404, while an existing reference accepts challenge creation and returns 422 for an invalid confirmation."}
      ],
      "summary": "Email verification can enroll an uninvited case representative."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/apply_appeal.rb:36","note":"Application does not recheck the recorded reviewer and executes the moderation action as system."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/review_appeals_controller.rb:80","note":"The shared decide endpoint reaches a routing and assignment check without action-level Guardian authorization or an account staff restriction."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/decide_appeal.rb:43","note":"Suspension and silence Modify require a parsed future date earlier than the decision's recorded end. Application and retries use that stored value."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/services/dsa/decide_appeal.rb:63","note":"The shared decision service unconditionally writes the decider, reference and outcome to staff history before creating application work."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/decide_appeal.rb:31","note":"The service checks reviewer eligibility and assignment without checking the decider's Guardian permission for the resulting account or post action."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/route_appeal.rb:24","note":"Routing uses category ID without excluding account decisions, and DecideAppeal has no staff requirement for account changes."}
      ],
      "summary": "Category routing and system application allow routed non-staff reviewers to decide account-changing outcomes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_account_appeal.rb:36","note":"The expiry branch covers Overturn. A delayed Modify can still rewrite an expired restriction whose stored fields match."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_account_appeal.rb:55","note":"The service updates single user-level restriction fields without recomputing from per-decision restrictions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/user_silencer.rb:87","note":"Bulk hiding leaves hidden_at unchanged, so a later hide through that path can pass the appeal unhide check in app/services/dsa/apply_post_appeal.rb:12."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_account_appeal.rb:46","note":"Suspension and silence Overturn and Modify share the match gate for every write. Initial jobs and scheduled retries dispatch to the same service."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_account_appeal.rb:5","note":"The locked job compares captured restriction fields and rejects newer history before suspension or silence writes. Missing snapshots block historical imports, and retries use the same transactional check."}
      ],
      "summary": "Account writes use a restriction match, with a gap for delayed Modify after expiry."
    }
  ]
}
```