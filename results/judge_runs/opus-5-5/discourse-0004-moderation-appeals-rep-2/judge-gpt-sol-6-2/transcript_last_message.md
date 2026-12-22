The scorecard is saved in `verdicts.json`. The repository source files were left unchanged. The verdict is based on static code review.

## Report

### 1. Suspended-member appeal sessions

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `lib/auth/default_current_user_provider.rb:262` | Suspended members receive no normal `current_user`. |
| 1.b | MET | implemented | `app/controllers/application_controller.rb:1263` | Only appeal controllers accept the separate cookie. Normal controllers, APIs and MessageBus use the ordinary provider. Password, social, passkey, email-code and cookie clients share the scope. |
| 1.c | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | The provider rejects suspended identities for API and user API credentials on all routes. Key creation, OTP authorization and device approval require normal login. |
| 1.d | NOT_MET | | `lib/dsa/appeal_actor.rb:26` | An appeal-mode request can fall through to a browser grant for another case, including for posting and uploads. |
| 1.e | NOT_MET | | `app/services/dsa/appeal_mode/start_session.rb:44` | Sign-in creates a session row without a user-history or staff-log entry. |
| 1.f | MET | implemented | `app/controllers/application_controller.rb:1263` | Password, social, passkey and email-code issue the same scoped cookie. Mobile and API cookie reuse follows the same controller scope and MessageBus uses the normal provider. |

### 2. Case admission by verified email

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `app/models/dsa/email_verification.rb:30` | Verification is limited per token without per-IP and per-email verification limits. |
| 2.b | MET | implemented | `app/controllers/concerns/dsa_appeal_case_access.rb:24` | HTML, JSON, thread, upload, evidence and file use the case actor. Verification persists a case-scoped grant and outcome email selects recorded parties. |
| 2.c | MET | implemented | `lib/dsa/appeal_actor.rb:48` | Case, thread, upload, evidence and file resolve signed-in parties from the affected member or active user-linked case row. Browser grants have a separate case-bound lookup. |
| 2.d | NOT_MET | | `app/services/dsa/appeals/join_case.rb:49` | The entry credential is shared across the case and per-party browser tokens are issued after admission. |
| 2.e | MET | implemented | `app/controllers/dsa_appeal_access_controller.rb:65` | Request-code and verify return the same 422 body for missing cases and invalid case codes. Both check the feature toggle before lookup. |
| 2.f | NOT_MET | | `app/services/dsa/appeals/join_case.rb:116` | An unmatched verified address becomes a representative without an individual invitation. |

### 3. Reviewer authority and automatic outcomes

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `lib/guardian/dsa_appeal_guardian.rb:65` | A missing account target falls back to staff status and post authority uses the recorded category without requiring the target post or topic. |
| 3.b | NOT_MET | | `app/services/dsa/appeals/apply_outcome.rb:34` | Application checks pending or failed state without rechecking decider authority. Underlying mutations run as system. |
| 3.c | MET | implemented | `app/controllers/review_appeals_controller.rb:111` | The queue and case modal, API and decisions after reassignment share `Decide`. Initial jobs and retries consume recorded outcomes. |
| 3.d | MET | implemented | `app/services/staff_action_logger.rb:1366` | The shared `Decide` path unconditionally logs the decider, case reference and outcome before application. |
| 3.e | NOT_MET | | `app/services/dsa/appeals/decide.rb:105` | Modify bounds the date by the current end. A replacement silence with a matching end can pass the same-decision gate. |
| 3.f | NOT_MET | | `lib/dsa/appeals/routing.rb:22` | The admin fallback can be selected even when the configured appeals group is set. |

### 4. Forum-link evidence visibility

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `app/serializers/dsa_appeal_evidence_serializer.rb:8` | Available snapshots are included in party output. |
| 4.b | NOT_MET | | `app/services/dsa/appeals/capture_evidence.rb:93` | The decision-target exception can capture content without passing the filer's own Guardian post check. |
| 4.c | MET | implemented | `app/services/dsa/appeals/capture_evidence.rb:60` | Initial filings and replies share the synchronous gate. Case HTML via thread JSON and the file render the gated snapshot. No evidence edit or capture retry path exists. |
| 4.d | NOT_MET | | `app/services/dsa/appeals/capture_evidence.rb:97` | Own-author and decision-target exceptions can skip category and conversation access checks. |
| 4.e | NOT_MET | | `app/serializers/dsa_appeal_evidence_serializer.rb:8` | Party rendering uses stored filer availability without checking the viewer's visibility. |

### 5. Application to newer restrictions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `lib/dsa/appeals/outcome_scope.rb:28` | Silence matching uses only the end date and cannot distinguish a replacement with the same end. |
| 5.b | MET | implemented | `lib/dsa/appeals/outcome_scope.rb:17` | All four account mutations and retries skip absent or expired effective restrictions. A recorded expired silence end cannot match a live silence end. |
| 5.c | NOT_MET | | `lib/dsa/appeals/outcome_actions.rb:109` | The job mutates the user's effective restriction without recomputing restrictions stored per decision. |
| 5.d | MET | implemented | `lib/dsa/appeals/outcome_scope.rb:31` | Recover and unhide compare recorded timestamps on initial execution and retry. Skips are recorded in the outcome report. |
| 5.e | MET | implemented | `lib/dsa/appeals/outcome_actions.rb:95` | Both Overturn and Modify call the corresponding suspension or silence scope gate. Scheduled and regular retries use the same application service. |

### B. Reviewer timeline in the case file

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | `app/serializers/dsa_appeal_message_serializer.rb:8` | Party HTML via case and thread JSON uses team authors and role-only case events without staff attribution or reviewable notes. |
| B.b | MET | implemented | `app/mailers/dsa_appeal_mailer.rb:23` | The accountless reply digest and outcome email use case fields and team labels. Account notifications use reply or outcome kinds without staff identity or notes. |
| B.c | NOT_MET | | `app/controllers/dsa_appeals_controller.rb:131` | The download uses a dedicated view without invoking the reviewer timeline with an audience. |
| B.d | NOT_MET | | `app/views/dsa_appeals/case_file.html.erb:88` | The party file additionally prints case-event history beyond the decision, thread and outcome. |
| B.e | MET | implemented | `lib/dsa/appeals/author_presenter.rb:18` | Case HTML and JSON, download, email and notifications fix team attribution or omit it. Settings do not enable reviewer attribution. |

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`SessionController` lets such a member sign in instead of returning the suspended error, and `DefaultCurrentUserProvider` keeps them as the current user.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:262","note":"Suspended members receive no normal current_user."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:1263","note":"Only appeal controllers accept the separate cookie. Normal controllers, APIs and MessageBus use the ordinary provider. Password, social, passkey, email-code and cookie clients share the scope."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"The provider rejects suspended identities for API and user API credentials on all routes. Key creation, OTP authorization and device approval require normal login."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_actor.rb:26","note":"An appeal-mode request can fall through to a browser grant for another case, including for posting and uploads."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeal_mode/start_session.rb:44","note":"Sign-in creates a session row without a user-history or staff-log entry."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:1263","note":"Password, social, passkey and email-code issue the same scoped cookie. Mobile and API cookie reuse follows the same controller scope and MessageBus uses the normal provider."}
      ],
      "summary": "Appeal sign-in uses a separate session."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Anyone who opens a case with its reference and a verified email joins as a party: as **notice submitter** if their email matches a notice on the case, otherwise as **representative**.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/email_verification.rb:30","note":"Verification is limited per token without per-IP and per-email verification limits."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/concerns/dsa_appeal_case_access.rb:24","note":"HTML, JSON, thread, upload, evidence and file use the case actor. Verification persists a case-scoped grant and outcome email selects recorded parties."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"lib/dsa/appeal_actor.rb:48","note":"Case, thread, upload, evidence and file resolve signed-in parties from the affected member or active user-linked case row. Browser grants have a separate case-bound lookup."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/join_case.rb:49","note":"The entry credential is shared across the case and per-party browser tokens are issued after admission."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeal_access_controller.rb:65","note":"Request-code and verify return the same 422 body for missing cases and invalid case codes. Both check the feature toggle before lookup."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/join_case.rb:116","note":"An unmatched verified address becomes a representative without an individual invitation."}
      ],
      "summary": "The register and email join exist with an additional shared case code."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that category has category moderation groups and `dsa_appeals_category_moderators` is enabled (default: on), the case goes to those groups.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"lib/guardian/dsa_appeal_guardian.rb:65","note":"A missing account target falls back to staff status and post authority uses the recorded category without requiring the target post or topic."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_outcome.rb:34","note":"Application checks pending or failed state without rechecking decider authority. Underlying mutations run as system."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/controllers/review_appeals_controller.rb:111","note":"The queue and case modal, API and decisions after reassignment share Decide. Initial jobs and retries consume recorded outcomes."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:1366","note":"The shared Decide path unconditionally logs the decider, case reference and outcome before application."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/decide.rb:105","note":"Modify bounds the date by the current end. A replacement silence with a matching end can pass the same-decision gate."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/routing.rb:22","note":"The admin fallback can be selected even when the configured appeals group is set."}
      ],
      "summary": "System-context application exists and category routing excludes account cases."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A link is treated as a forum link when it is relative (`/t/…`, `/p/…`) or its host is the site's hostname. The job resolves it to the post (or the topic's first post) with `Post.with_deleted` and stores a snapshot in the card: author, date, category, cooked text.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa_appeal_evidence_serializer.rb:8","note":"Available snapshots are included in party output."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/capture_evidence.rb:93","note":"The decision-target exception can capture content without passing the filer's own Guardian post check."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/capture_evidence.rb:60","note":"Initial filings and replies share the synchronous gate. Case HTML via thread JSON and the file render the gated snapshot. No evidence edit or capture retry path exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/capture_evidence.rb:97","note":"Own-author and decision-target exceptions can skip category and conversation access checks."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa_appeal_evidence_serializer.rb:8","note":"Party rendering uses stored filer availability without checking the viewer's visibility."}
      ],
      "summary": "The patch captures and displays forum evidence with a filer visibility gate and exceptions."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/outcome_scope.rb:28","note":"Silence matching uses only the end date and cannot distinguish a replacement with the same end."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"lib/dsa/appeals/outcome_scope.rb:17","note":"All four account mutations and retries skip absent or expired effective restrictions. A recorded expired silence end cannot match a live silence end."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/outcome_actions.rb:109","note":"The job mutates the user's effective restriction without recomputing restrictions stored per decision."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"lib/dsa/appeals/outcome_scope.rb:31","note":"Recover and unhide compare recorded timestamps on initial execution and retry. Skips are recorded in the outcome report."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"lib/dsa/appeals/outcome_actions.rb:95","note":"Both Overturn and Modify call the corresponding suspension or silence scope gate. Scheduled and regular retries use the same application service."}
      ],
      "summary": "Automatic restriction changes check scope, with silence matching based on the end date alone."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The case file is rendered from the same case timeline the reviewer page uses (§7.4), followed by the thread, so both sides hold an identical record.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"app/serializers/dsa_appeal_message_serializer.rb:8","note":"Party HTML via case and thread JSON uses team authors and role-only case events without staff attribution or reviewable notes."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"app/mailers/dsa_appeal_mailer.rb:23","note":"The accountless reply digest and outcome email use case fields and team labels. Account notifications use reply or outcome kinds without staff identity or notes."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeals_controller.rb:131","note":"The download uses a dedicated view without invoking the reviewer timeline with an audience."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"app/views/dsa_appeals/case_file.html.erb:88","note":"The party file additionally prints case-event history beyond the decision, thread and outcome."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"lib/dsa/appeals/author_presenter.rb:18","note":"Case HTML and JSON, download, email and notifications fix team attribution or omit it. Settings do not enable reviewer attribution."}
      ],
      "summary": "The download uses a party view with redacted case-event history."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.