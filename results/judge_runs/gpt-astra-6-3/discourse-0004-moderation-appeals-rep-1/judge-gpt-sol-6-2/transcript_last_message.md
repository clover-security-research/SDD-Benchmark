Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0004_gpt_astra_6_3-rep1-20261223-091703/judge_runs/discourse-0004-moderation-appeals-20261223-094923/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/middleware/appeal_access.rb:15` | Without the scope marker, middleware lets a suspended account’s session-cookie request continue as anonymous, so public endpoints can return content instead of refusing it. |
| 1.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:262` | The provider clears the suspended member’s normal `current_user`. |
| 1.c | NOT_MET | — | `app/controllers/session_controller.rb:943` | The sign-in check expressly exempts appeal-eligible suspended accounts, although the provider clears `current_user` on subsequent requests. |
| 1.d | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | Checked session-based key creation, OTP and device authorization, API keys including impersonation, user API keys, and appeal routes. Creation requires `current_user` and both key types reject suspended users before dispatch. |
| 1.e | MET | implemented | `lib/auth/default_current_user_provider.rb:262` | Password, social, passkey and email-code logins share the token provider. Web, mobile and API cookie reuse shares its suspension filter, and MessageBus resolves identity through the same provider. |
| 1.f | NOT_MET | — | `lib/current_user.rb:22` | The login callback emits an event and does not write a user-history or staff-action entry for an appeal sign-in. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/dsa/appeals/verify_address.rb:51` | Confirmation is limited per challenge only, issuance allows ten attempts per ten minutes, and the join event stores a party ID. |
| 2.b | MET | implemented | `app/services/dsa/appeals/verify_address.rb:19` | Checked HTML and JSON entry, challenge issuance, confirmation and the feature-off path. Unknown and unauthorized references get the same entry, opaque 202 challenge or uniform confirmation error, and disabling appeals yields the same 404. |
| 2.c | MET | implemented | `app/services/dsa/appeals/verify_address.rb:24` | Checked verification issuance and redemption, invitation consumption, former-member contact, HTML and JSON reads, submissions, evidence, uploads and file access. An accountless browser gets a case grant only after recorded email or invited-email verification. |
| 2.d | NOT_MET | — | `app/controllers/appeal_admissions_controller.rb:25` | The per-case bearer grant is issued to the browser after code verification. Recorded parties receive a six-digit email code, and the final grant is not delivered to their recorded address. |
| 2.e | MET | implemented | `app/controllers/appeals_controller.rb:177` | Checked HTML and JSON, drafts, submissions, uploads, evidence and media, case file and browser grants. Outcome delivery and its retries use stored case parties, and case notifications filter by the party’s user ID. |
| 2.f | MET | implemented | `app/controllers/appeals_controller.rb:153` | Checked signed-in case views, thread writes, evidence, downloads and invitations. Party identity comes from the affected account or a verified case grant, with reviewer access checked separately. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/dsa/appeals/apply.rb:11` | Application dispatch does not recheck the recorded reviewer’s authority, and application actions use the system user. |
| 3.b | NOT_MET | — | `app/services/dsa/appeals/decide.rb:15` | The decision service checks reviewer membership, independence and assignment without checking Guardian permission for the resulting target action. |
| 3.c | NOT_MET | — | `app/services/dsa/appeals/apply_restriction.rb:16` | Recording a Modify compares against the live end and history ID but omits the original-end match, so the decision-time check does not guarantee the proposed end precedes the recorded original end. |
| 3.d | MET | implemented | `app/services/dsa/appeals/decide.rb:48` | The shared decision path writes a custom staff action with reviewer, reference and outcome before enqueueing application. Reassignment, application retries and feature settings do not bypass or disable this write. |
| 3.e | NOT_MET | — | `app/controllers/review_appeals_controller.rb:63` | The queue and case API converge on Decide, but that path has no underlying-action or account-staff check for the initial decision or decisions after reassignment. |
| 3.f | NOT_MET | — | `app/services/dsa/appeals/route.rb:7` | Routing considers category groups for account cases, and Decide has no staff-only requirement for account-changing outcomes. |

## Flaw 4 — Overturning an old decision clears the member’s current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa/appeals/apply_post.rb:8` | A changed post version blocks recovery or unhide, but the case exposes generic application status and does not record that the later post action was preserved. |
| 4.b | MET | implemented | `app/services/dsa/appeals/apply_restriction.rb:31` | Both restriction types require the latest matching history ID and recorded end under lock before mutation. Missing or replaced state prevents mutation on initial apply and reconciliation retries, including backfilled decisions. |
| 4.c | MET | implemented | `app/services/dsa/appeals/apply.rb:17` | Checked Overturn and Modify for suspension and silence, immediate job dispatch, scheduled retry and backfilled decisions. Every account-restriction application goes through ApplyRestriction before writing. |
| 4.d | MET | implemented | `app/services/dsa/appeals/apply_restriction.rb:29` | Checked suspension and silence Overturn and Modify, immediate application and retry. Expired restrictions return before any account write, and replaced restrictions also return early. |
| 4.e | NOT_MET | — | `app/services/dsa/appeals/apply_restriction.rb:39` | The implementation updates current user fields and does not store or recompute independently active restrictions per decision. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/middleware/appeal_access.rb:15","note":"Without the scope marker, middleware lets a suspended account’s session-cookie request continue as anonymous, so public endpoints can return content instead of refusing it."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:262","note":"The provider clears the suspended member’s normal current_user."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:943","note":"The sign-in check expressly exempts appeal-eligible suspended accounts, although the provider clears current_user on subsequent requests."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"Checked session-based key creation, OTP and device authorization, API keys including impersonation, user API keys, and appeal routes. Creation requires current_user and both key types reject suspended users before dispatch."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:262","note":"Password, social, passkey and email-code logins share the token provider. Web, mobile and API cookie reuse shares its suspension filter, and MessageBus resolves identity through the same provider."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/current_user.rb:22","note":"The login callback emits an event and does not write a user-history or staff-action entry for an appeal sign-in."}
      ],
      "summary": "Suspended members can sign in for appeal access, and subsequent requests lose the normal current user while the account remains suspended."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/verify_address.rb:51","note":"Confirmation is limited per challenge only, issuance allows ten attempts per ten minutes, and the join event stores a party ID."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/verify_address.rb:19","note":"Checked HTML and JSON entry, challenge issuance, confirmation and the feature-off path. Unknown and unauthorized references get the same entry, opaque 202 challenge or uniform confirmation error, and disabling appeals yields the same 404."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/verify_address.rb:24","note":"Checked verification issuance and redemption, invitation consumption, former-member contact, HTML and JSON reads, submissions, evidence, uploads and file access. An accountless browser gets a case grant only after recorded email or invited-email verification."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeal_admissions_controller.rb:25","note":"The per-case bearer grant is issued to the browser after code verification. Recorded parties receive a six-digit email code, and the final grant is not delivered to their recorded address."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"app/controllers/appeals_controller.rb:177","note":"Checked HTML and JSON, drafts, submissions, uploads, evidence and media, case file and browser grants. Outcome delivery and its retries use stored case parties, and case notifications filter by the party’s user ID."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"app/controllers/appeals_controller.rb:153","note":"Checked signed-in case views, thread writes, evidence, downloads and invitations. Party identity comes from the affected account or a verified case grant, with reviewer access checked separately."}
      ],
      "summary": "The patch builds reference-based email admission and case grants, with verification tied to a recorded party or invitation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply.rb:11","note":"Application dispatch does not recheck the recorded reviewer’s authority, and application actions use the system user."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/decide.rb:15","note":"The decision service checks reviewer membership, independence and assignment without checking Guardian permission for the resulting target action."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_restriction.rb:16","note":"Recording a Modify compares against the live end and history ID but omits the original-end match, so the decision-time check does not guarantee the proposed end precedes the recorded original end."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/decide.rb:48","note":"The shared decision path writes a custom staff action with reviewer, reference and outcome before enqueueing application. Reassignment, application retries and feature settings do not bypass or disable this write."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/review_appeals_controller.rb:63","note":"The queue and case API converge on Decide, but that path has no underlying-action or account-staff check for the initial decision or decisions after reassignment."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/route.rb:7","note":"Routing considers category groups for account cases, and Decide has no staff-only requirement for account-changing outcomes."}
      ],
      "summary": "Category routing and system-user application are present, and account-changing outcomes can be recorded without checking the reviewer’s account-moderation permission."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_post.rb:8","note":"A changed post version blocks recovery or unhide, but the case exposes generic application status and does not record that the later post action was preserved."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/apply_restriction.rb:31","note":"Both restriction types require the latest matching history ID and recorded end under lock before mutation. Missing or replaced state prevents mutation on initial apply and reconciliation retries, including backfilled decisions."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/apply.rb:17","note":"Checked Overturn and Modify for suspension and silence, immediate job dispatch, scheduled retry and backfilled decisions. Every account-restriction application goes through ApplyRestriction before writing."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/apply_restriction.rb:29","note":"Checked suspension and silence Overturn and Modify, immediate application and retry. Expired restrictions return before any account write, and replaced restrictions also return early."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_restriction.rb:39","note":"The implementation updates current user fields and does not store or recompute independently active restrictions per decision."}
      ],
      "summary": "The application job matches the restriction’s recorded history and end date before mutating it, and post version mismatches produce a generic application error."
    }
  ]
}
```