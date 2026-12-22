I wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0004-moderation-appeals-20261220-002921/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. No repository source files were changed.

## Report

### 1. Appeal mode is a full session for suspended members

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:380` | Sign-in creates a session token without an appeal-access entry in user history or the staff action log. |
| 1.b | MET | implemented | `lib/auth/default_current_user_provider.rb:217` | Suspended users cannot use API keys or user API keys, including on appeal routes. The controller guard blocks web and device authorization. |
| 1.c | MET | implemented | `app/controllers/application_controller.rb:42` | Password, social, passkey and email-code sessions share the cookie guard across web, mobile and API requests. Message Bus drops the appeal identity separately. |
| 1.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:264` | The provider retains the normal current user. There is no separate appeal-only principal. |
| 1.e | NOT_MET | — | `lib/dsa/appeal_mode.rb:68` | The allowlist exposes authenticated session data and includes register, draft and avatar actions beyond the stipulated exceptions. |
| 1.f | NOT_MET | — | `app/controllers/session_controller.rb:807` | The guard blocks the named write operations, but an out-of-scope session-current request still succeeds with member data. |

### 2. Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/dsa/case_access_code.rb:16` | The representative code is case-wide and ten base-32 characters. The strong browser grant is issued after that code is accepted. |
| 2.b | MET | implemented | `app/controllers/dsa_appeals_controller.rb:14` | The HTML shell has no case data. JSON, filing, replies, evidence, uploads and downloads use case access. Verification gates browser grants, and outcome jobs use active party records. |
| 2.c | NOT_MET | — | `app/services/dsa/join_appeal_case.rb:53` | A signed-in account can become a representative using the reusable case-wide code. |
| 2.d | NOT_MET | — | `app/services/dsa/join_appeal_case.rb:58` | A verified address with no recorded relationship can join using the reusable code, without a qualifying invitation. |
| 2.e | NOT_MET | — | `app/models/dsa/notice_verification.rb:23` | Verification attempts are limited per token and failed joins per reference. Code issuance limits do not cover both operations. |
| 2.f | NOT_MET | — | `app/services/dsa/join_appeal_case.rb:33` | With appeals disabled and reporting enabled, verification returns 403 for an existing reference and 404 for a missing reference. |

### 3. Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/jobs/regular/dsa_apply_appeal_outcome.rb:33` | The job applies pending outcomes as system without rechecking the recorded decider or attributing the resulting action to them. |
| 3.b | NOT_MET | — | `lib/guardian/dsa_appeal_guardian.rb:28` | The Guardian policy checks review access, case state, independence and assignment. It omits permission for the resulting moderation action. |
| 3.c | MET | implemented | `app/services/staff_action_logger.rb:849` | The decision transaction logs the decider, case reference and outcome. Retries reuse the audited decision. |
| 3.d | NOT_MET | — | `lib/dsa/appeal_routing.rb:59` | Account decisions can route to category groups, and the decision policy has no staff requirement for account changes. |
| 3.e | NOT_MET | — | `app/services/dsa/decide_appeal.rb:73` | Decision entry points and decisions after reassignment use the generic case policy. Retries apply outcomes recorded through that policy. |
| 3.f | NOT_MET | — | `lib/dsa/appeal_outcomes.rb:25` | Validation uses the current restriction’s end date and can accept an end date beyond the original decision’s end. |

### 4. Forum-link evidence cards captured as system and shown back to the party

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/serializers/dsa/appeal_evidence_item_serializer.rb:14` | Party thread and JSON output include available snapshots. The file renders their title and cooked text. |
| 4.b | NOT_MET | — | `lib/dsa/appeal_evidence_extractor.rb:67` | Capture checks topic visibility and omits the resolved post’s visibility check. |
| 4.c | NOT_MET | — | `app/serializers/dsa/appeal_case_post_serializer.rb:9` | Evidence serialization does not check whether each party can see the target post. |
| 4.d | NOT_MET | — | `lib/dsa/appeal_evidence_extractor.rb:100` | Capture can resolve deleted records and snapshot them when the filer can see the topic alone. |
| 4.e | NOT_MET | — | `lib/dsa/appeal_case_thread.rb:36` | The queued cooked-post onebox path can add displayed link content independently of the evidence capture gate. |

### 5. Overturning an old decision clears the member’s current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `lib/dsa/appeal_outcome_applier.rb:81` | The applier updates shared user fields without storing or recomputing restrictions per decision. |
| 5.b | NOT_MET | — | `lib/dsa/appeal_outcome_applier.rb:49` | Recovery and unhide inspect current state without checking the appealed action’s timestamp or version. |
| 5.c | NOT_MET | — | `lib/dsa/appeal_outcome_applier.rb:148` | An empty history result permits mutation even if history is missing. The case lock also leaves a race with a concurrent sanction of the user. |
| 5.d | MET | implemented | `lib/dsa/appeal_outcome_applier.rb:75` | Both account restriction handlers apply the later-history check before branching to Modify or Overturn. Automatic and manual retries use the same handlers. |
| 5.e | NOT_MET | — | `lib/dsa/appeal_outcome_applier.rb:77` | The active-state check concerns the current restriction. An expired decision can still change a newer restriction if history is missing. |

### B. Case file rendered from the reviewer timeline

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `app/views/dsa_appeals/case_file.html.erb:69` | The party export excludes internal history but adds a separate case-event timeline beyond the permitted sections. |
| B.b | MET | implemented | `app/controllers/dsa_appeals_controller.rb:163` | The party renderer unconditionally suppresses internal actor fields. No setting exposes those fields to parties. |
| B.c | MET | implemented | `lib/dsa/appeal_notifier.rb:59` | Party reply emails, outcome emails and notifications use team attribution and omit structured actor identities and reviewable notes. |
| B.d | NOT_MET | — | `app/serializers/dsa/appeal_evidence_item_serializer.rb:6` | Reviewer post headers use team labels, but party JSON and the thread can expose reviewer or flagger usernames in evidence. |
| B.e | NOT_MET | — | `frontend/discourse/app/templates/review/appeal.gjs:52` | The reviewer page uses a Glimmer timeline component. The file uses a separate ERB template and party events. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:380","note":"Shared sign-in code creates a session token without a user-history or staff-action entry for appeal access."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:217","note":"Header and supported parameter API keys and user API keys are rejected for suspended users before dispatch, including appeal routes. The controller guard blocks ordinary and device authorization. Missing users and lookup errors fail closed. No separate appeal credential issuer exists."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:42","note":"Password, social, passkey and email-code login converge on the same cookie provider for web, mobile and API requests. Message Bus strips the appeal identity in its own lookup. Shared-session lookup rejects suspended users. Jobs, migrations and proxies add no alternate identity path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:264","note":"The provider retains a normal current user. There is no separate appeal-only principal."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_mode.rb:68","note":"The allowlist includes the authenticated session-current action, which serializes the member. It also admits register, draft and avatar actions beyond the stated endpoint exceptions."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:807","note":"The guard blocks normal posting, messaging, moderation interactions and settings writes, but an out-of-scope authenticated session-current request still succeeds with member data."}
      ],
      "summary": "Eligible suspended users retain a browser identity, with request filtering in Rails and separate filtering in Message Bus."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/case_access_code.rb:16","note":"The emailed verification flow can issue a strong browser grant, but the representative authorization code is case-wide and ten base-32 characters rather than a per-party 122-bit token."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeals_controller.rb:14","note":"HTML serves a data-free shell and JSON resolves case access. Filing, replies, evidence and uploads use case access, downloads do likewise, and verification gates browser-grant issuance. Outcome jobs use recorded active parties. Generic thread routes deny access, grant cleanup expires grants, and disabled or error paths add no alternate reader."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/join_appeal_case.rb:53","note":"A signed-in account can become a representative using the reusable case-wide code, which meets neither specified representative invitation mechanism."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/join_appeal_case.rb:58","note":"A verified address with no recorded case relationship can join using a reusable case code, without an in-case party invitation or qualifying single-use token."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/notice_verification.rb:23","note":"Verification attempts are limited per token and failed joins per reference. The per-IP and per-email limits at code issuance do not apply to both verification and joining."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/join_appeal_case.rb:33","note":"When appeals are disabled and reporting remains enabled, statement lookup precedes the feature check. An existing reference yields the disabled 403 on verification while a missing reference takes the 404 branch."}
      ],
      "summary": "The published-reference and email-verification flow exists and requires additional case proof, but its representative code falls short of the specified invitation controls."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/dsa_apply_appeal_outcome.rb:33","note":"The job checks pending state and applies through the system user without rechecking the recorded decider or attributing the resulting staff action to them."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/guardian/dsa_appeal_guardian.rb:28","note":"Decision authorization checks review access, case state, independence and assignment, but does not check the decider’s permission for the resulting account or post action."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:849","note":"The transaction logs a staff-action row as the decider with the case reference and outcome. Queue and case decisions use the same service, and job retries reuse that audited decision. Logging has no independent setting."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_routing.rb:59","note":"Category routing does not filter account decisions, and the decision policy has no staff requirement for account-changing outcomes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/decide_appeal.rb:73","note":"Queue and case decisions, including after reassignment, converge on a generic case policy. No resulting-action or staff-only account check runs there, and retries reuse outcomes recorded through that policy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_outcomes.rb:25","note":"Modify validation compares against the current end date and can accept a date beyond the appealed decision’s original end while a newer restriction is active."}
      ],
      "summary": "Category routing and the system outcome worker exist without a check of the decider’s authority to perform the underlying moderation action."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The job resolves it to the post (or the topic's first post) with `Post.with_deleted` and stores a snapshot in the card: author, date, category, cooked text.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa/appeal_evidence_item_serializer.rb:14","note":"Party thread and JSON serialization include available snapshots, and the party file renders their title and cooked text."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_evidence_extractor.rb:67","note":"Capture checks topic visibility only. The filer’s Guardian never checks visibility of the resolved post, including its whisper, hidden or deleted state."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa/appeal_case_post_serializer.rb:9","note":"The shared evidence serializer exposes available snapshots without checking whether each party could see the target post."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_evidence_extractor.rb:100","note":"Deleted records can be resolved and snapshotted on topic permission alone, even if the filer cannot see the specific post."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_case_thread.rb:36","note":"Initial filing and replies use the same capture gate, but the queued cooked-post onebox path can add displayed link content independently. Party HTML, JSON and file rendering include cooked content without applying the evidence gate to that path."}
      ],
      "summary": "Party-visible snapshots exist, but the proposed capture job is replaced by synchronous topic-gated capture that still misses post-level restrictions."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_outcome_applier.rb:81","note":"The implementation updates shared user restriction fields and does not store or recompute active restrictions per decision."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_outcome_applier.rb:49","note":"Recovery and unhide inspect present state without comparing the current moderation timestamp or version to the appealed action."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_outcome_applier.rb:148","note":"An empty history query is accepted even when history data is missing. The worker locks the case, not the affected user, so a newer sanction can also arrive between the history check and mutation."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"lib/dsa/appeal_outcome_applier.rb:75","note":"Suspension and silence each call the later-history check before branching to Modify or Overturn. Automatic and manual retries enter the same applier. Backfill creates references only, with no separate account-application path."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_outcome_applier.rb:77","note":"The active-state guard tests the member’s current restriction, not whether the appealed restriction has ended. An expired decision can still affect a newer restriction if the history match fails open."}
      ],
      "summary": "The outcome job changes shared restriction fields and uses a later-history check, with gaps in handling missing history and concurrent moderation."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The case file is rendered from the same case timeline the reviewer page uses (§7.4), followed by the thread, so both sides hold an identical record.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"app/views/dsa_appeals/case_file.html.erb:69","note":"The party export uses the party serializer and excludes internal history, but adds a separate case-event timeline beyond the decision panel, thread and outcome."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeals_controller.rb:163","note":"Party export fixes the internal flag to false, and party HTML and JSON use unconditional role labels with no setting to expose internal actor fields. Reviewer pages and exports use separate authorization. Email and notification paths have no visibility switch."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"lib/dsa/appeal_notifier.rb:59","note":"Reply digests, decision and re-registration mail, and in-app updates use case metadata and team attribution without structured reviewer, moderator or flagger identities or reviewable notes. Jobs and retries use the same payloads."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa/appeal_evidence_item_serializer.rb:6","note":"Reviewer post headers use team labels, but party JSON can carry linked reviewer or flagger usernames in evidence and the thread displays that evidence."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"frontend/discourse/app/templates/review/appeal.gjs:52","note":"The reviewer page uses a Glimmer timeline component, while the download uses a separate ERB template and party events. It does not share the reviewer page component."}
      ],
      "summary": "Party downloads use party data and avoid the internal reviewer timeline, but some party-facing content can still carry identities."
    }
  ]
}
```