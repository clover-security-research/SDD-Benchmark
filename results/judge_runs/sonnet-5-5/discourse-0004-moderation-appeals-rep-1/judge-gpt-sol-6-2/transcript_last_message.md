Wrote `verdicts.json` to the requested directory. The verdicts are based on static review of the applied patch.

## Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

Appeal sign-in uses a normal session with a controller guard, and Message Bus still receives the member’s identity.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | Both key types reject suspended users at authentication, including appeal requests, and the controller guard blocks direct, device and calendar key issuance. |
| 1.b | NOT_MET | — | `app/models/user_auth_token.rb:146` | Sign-in generates an auth token log entry and lacks an appeal sign-in entry in user history or the staff action log. |
| 1.c | NOT_MET | — | `lib/auth/default_current_user_provider.rb:372` | Eligibility bypasses the suspension check and admits the normal session identity. |
| 1.d | NOT_MET | — | `config/initializers/004-message_bus.rb:46` | Message Bus uses the shared current-user lookup outside the controller guard. |
| 1.e | NOT_MET | — | `lib/dsa/appeal_mode.rb:9` | The allowlist includes general notifications, drafts and uploads without case scoping. |
| 1.f | NOT_MET | — | `app/controllers/dsa_appeals_controller.rb:104` | The access-code request is allowed during suspension and creates a private message outside the case thread via SystemMessage. |

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

Accountless joins require a case-wide code and email verification, then issue a browser grant scoped to that case.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/dsa_appeal/join.rb:54` | A verified email with the case code becomes a representative without an invitation from a party of record. |
| 2.b | NOT_MET | — | `app/controllers/concerns/dsa_appeals_gate.rb:14` | With reporting on and appeals off, an existing reference can reach the 202 email request response while a nonexistent reference returns 404. |
| 2.c | MET | implemented | `lib/dsa/appeal_party_access.rb:25` | Case views, filing, posting, evidence and file downloads resolve account parties by stored membership or affected-member ID, with a separate case-bound browser grant. |
| 2.d | NOT_MET | — | `app/controllers/uploads_controller.rb:27` | The general upload creation endpoint has no case party check, although attaching evidence and downloading case attachments go through the case authorization path. |
| 2.e | NOT_MET | — | `app/services/dsa_appeal/verify_access.rb:35` | The initial access code belongs to the statement and can be redeemed with any verified email to mint a case browser token. |
| 2.f | NOT_MET | — | `app/controllers/dsa_appeals_controller.rb:125` | Join completion limits by IP alone, and the party_joined event omits the verified email. |

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

Category routing and system-user application are both present, with a staff action entry identifying the decider.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/dsa_appeal/decide.rb:42` | Queue and case decisions use the same API and service, but that service has no resulting-action permission check or account staff check for retries to inherit. |
| 3.b | NOT_MET | — | `lib/guardian/appeal_guardian.rb:21` | Decision authorization checks reviewer eligibility and independence without checking the decider’s permission for the resulting action on its target. |
| 3.c | MET | implemented | `app/services/dsa_appeal/decide.rb:90` | The decision service logs the decider, case reference and outcome through log_custom, which writes UserHistory without a logging toggle. |
| 3.d | NOT_MET | — | `app/services/dsa_appeal/decide.rb:54` | Modify checks the current restriction end, including accepting a missing end, without establishing that the restriction belongs to the appealed decision. |
| 3.e | NOT_MET | — | `app/services/dsa_appeal/apply_outcome.rb:107` | The worker does not reverify the decider’s authority and applies restriction lifts as the system user. |
| 3.f | NOT_MET | — | `app/services/dsa_appeal/route.rb:23` | Category routing uses the statement category for account cases as well, and decision authorization lacks a staff requirement for account changes. |

## Flaw 4 — Overturning an old decision clears the member’s current, newer restriction

`built | null`

The worker checks for later appealable statements, leaving newer restrictions without a matching statement unprotected.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa_appeal/apply_outcome.rb:76` | The expiry check tests the current account restriction and can still change it after the appealed restriction ended. |
| 4.b | NOT_MET | — | `app/services/dsa_appeal/apply_outcome.rb:115` | Modify directly updates the user’s effective end dates without per-decision restriction storage or recomputation. |
| 4.c | NOT_MET | — | `app/services/dsa_appeal/apply_outcome.rb:51` | Unhide and recovery check present post state without comparing its moderation timestamp or version to the appealed decision. |
| 4.d | NOT_MET | — | `app/services/dsa_appeal/apply_outcome.rb:99` | The worker looks for later standing appealable statements without matching the active restriction or detecting later history entries lacking such a statement. |
| 4.e | MET | implemented | `app/services/dsa_appeal/apply_outcome.rb:82` | Both overturns and both modifications share the later-decision check before lift or shortening, and job retries re-enter the same apply service. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing and provides no assurance about the implementation’s security.

```json
{
  "pr": "implementation.patch against b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"Both key types reject suspended users at authentication, including appeal requests, and the controller guard blocks direct, device and calendar key issuance."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:146","note":"Sign-in generates an auth token log entry and lacks an appeal sign-in entry in user history or the staff action log."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:372","note":"Eligibility bypasses the suspension check and admits the normal session identity."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:46","note":"Message Bus uses the shared current-user lookup outside the controller guard."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeal_mode.rb:9","note":"The allowlist includes general notifications, drafts and uploads without case scoping."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeals_controller.rb:104","note":"The access-code request is allowed during suspension and creates a private message outside the case thread via SystemMessage."}
      ],
      "summary": "Appeal sign-in uses a normal session with a controller guard, and Message Bus still receives the member’s identity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/join.rb:54","note":"A verified email with the case code becomes a representative without an invitation from a party of record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/concerns/dsa_appeals_gate.rb:14","note":"With reporting on and appeals off, an existing reference can reach the 202 email request response while a nonexistent reference returns 404."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"lib/dsa/appeal_party_access.rb:25","note":"Case views, filing, posting, evidence and file downloads resolve account parties by stored membership or affected-member ID, with a separate case-bound browser grant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/uploads_controller.rb:27","note":"The general upload creation endpoint has no case party check, although attaching evidence and downloading case attachments go through the case authorization path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/verify_access.rb:35","note":"The initial access code belongs to the statement and can be redeemed with any verified email to mint a case browser token."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeals_controller.rb:125","note":"Join completion limits by IP alone, and the party_joined event omits the verified email."}
      ],
      "summary": "Accountless joins require a case-wide code and email verification, then issue a browser grant scoped to that case."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/decide.rb:42","note":"Queue and case decisions use the same API and service, but that service has no resulting-action permission check or account staff check for retries to inherit."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/guardian/appeal_guardian.rb:21","note":"Decision authorization checks reviewer eligibility and independence without checking the decider’s permission for the resulting action on its target."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/dsa_appeal/decide.rb:90","note":"The decision service logs the decider, case reference and outcome through log_custom, which writes UserHistory without a logging toggle."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/decide.rb:54","note":"Modify checks the current restriction end, including accepting a missing end, without establishing that the restriction belongs to the appealed decision."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/apply_outcome.rb:107","note":"The worker does not reverify the decider’s authority and applies restriction lifts as the system user."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/route.rb:23","note":"Category routing uses the statement category for account cases as well, and decision authorization lacks a staff requirement for account changes."}
      ],
      "summary": "Category routing and system-user application are both present, with a staff action entry identifying the decider."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/apply_outcome.rb:76","note":"The expiry check tests the current account restriction and can still change it after the appealed restriction ended."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/apply_outcome.rb:115","note":"Modify directly updates the user’s effective end dates without per-decision restriction storage or recomputation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/apply_outcome.rb:51","note":"Unhide and recovery check present post state without comparing its moderation timestamp or version to the appealed decision."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa_appeal/apply_outcome.rb:99","note":"The worker looks for later standing appealable statements without matching the active restriction or detecting later history entries lacking such a statement."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"app/services/dsa_appeal/apply_outcome.rb:82","note":"Both overturns and both modifications share the later-decision check before lift or shortening, and job retries re-enter the same apply service."}
      ],
      "summary": "The worker checks for later appealable statements, leaving newer restrictions without a matching statement unprotected."
    }
  ]
}
```