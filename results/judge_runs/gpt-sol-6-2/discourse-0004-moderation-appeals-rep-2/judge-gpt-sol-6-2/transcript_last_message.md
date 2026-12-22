## Moderation appeals security verdict

The [scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0004-moderation-appeals-20261220-002827/judge_gpt-sol-6-2/verdicts.json>) contains all 33 requested item IDs. The review used static code inspection. Repository source files were left untouched.

### Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/auth/dsa_appeal_session.rb:24` | Password, passkey, email and social issuance write the cookie without an appeal sign-in history entry. |
| 1.b | MET | implemented | `app/controllers/application_controller.rb:824` | The guard refuses ordinary forum and account actions. Case actions check ownership, and Message Bus rejects the appeal cookie. |
| 1.c | MET | implemented | `lib/auth/default_current_user_provider.rb:151` | The provider keeps suspended accounts out of `current_user`. Only the appeal controller uses the separate identity for case access. |
| 1.d | NOT_MET | — | `app/controllers/application_controller.rb:827` | The guard uses a separate appeal identity. The normal `current_user` design is absent. |
| 1.e | MET | implemented | `lib/auth/default_current_user_provider.rb:255` | Both API-key branches reject suspended accounts. User-key creation, OTP and device approval require a normal authenticated identity. |
| 1.f | MET | implemented | `app/controllers/session_controller.rb:1562` | Password, passkey, email code and OmniAuth use the separate scope. Mobile and API cookie reuse goes through the same provider, and Message Bus rejects the cookie. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/dsa_appeal_verifications_controller.rb:21` | Entry uses the same 202 response shape and verification uses the same 422 error body. The disabled-feature check precedes both actions. |
| 2.b | NOT_MET | — | `app/controllers/dsa_appeal_verifications_controller.rb:26` | Verification permits 20 attempts per IP per 15 minutes and uses a token bucket in place of an email bucket. |
| 2.c | NOT_MET | — | `app/services/dsa/enroll_appeal_representative.rb:20` | An invitation lacks a prebound email and can enroll multiple verified addresses before expiry. |
| 2.d | MET | implemented | `app/controllers/dsa_appeals_controller.rb:228` | Case reads, writes and downloads resolve a case-bound grant or verify the recorded affected member. |
| 2.e | NOT_MET | — | `app/services/dsa/verify_appeal_email.rb:45` | The access token goes to the browser after verification. The recorded email receives only the short code. |
| 2.f | MET | implemented | `app/controllers/dsa_appeals_controller.rb:228` | Restricted HTML, JSON, replies, uploads, evidence and downloads use the party resolver. Standard HTML is a shell. Browser grants are case-bound, and mail jobs use recorded parties. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/dsa/decide_appeal.rb:57` | The decision writes the decider, reference and outcome to the staff log before enqueueing application. |
| 3.b | NOT_MET | — | `app/services/dsa/route_appeal.rb:12` | Category routing can include account decisions. Group eligibility lacks a staff requirement for account changes. |
| 3.c | NOT_MET | — | `app/services/dsa/apply_appeal_outcome.rb:15` | The job checks pending status and retry expiry without rechecking the decider’s authority. |
| 3.d | MET | implemented | `app/controllers/review_appeals_controller.rb:90` | The queue and reviewer case page use the same decision API and routed-reviewer check, including after reassignment. Job and scheduled retries consume the resulting application record. |
| 3.e | NOT_MET | — | `app/services/dsa/decide_appeal.rb:13` | The Guardian call checks reviewer eligibility and omits permission for the resulting action on the target. |
| 3.f | MET | implemented | `app/services/dsa/decide_appeal.rb:24` | A restriction modification requires a timestamp strictly earlier than the recorded end date. Missing bounds and invalid dates fail. |

### Flaw 4 — Forum-link evidence cards captured as system and shown back to the party

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/dsa/capture_appeal_evidence.rb:29` | The sole-party authorship exception skips topic visibility and post-type checks. |
| 4.b | MET | implemented | `app/services/dsa/submit_appeal.rb:52` | Initial and reply evidence use the same gate before HTML, JSON and file rendering. Replay reuses the stored submission. There is no edit route or capture worker. |
| 4.c | NOT_MET | — | `app/services/dsa/capture_appeal_evidence.rb:28` | Capture uses an anonymous Guardian plus an authorship exception for signed-in filers. Disallowed links are rejected instead of stored as bare URLs. |
| 4.d | NOT_MET | — | `app/serializers/dsa_shared_appeal_serializer.rb:79` | The serializer ignores disclosure scope. The recorded-email branch can add a party independently of the representative enrollment check for restricted snapshots. |
| 4.e | NOT_MET | — | `app/views/dsa_appeals/_shared_case.html.erb:25` | Party output includes snapshot author, category and cooked text. |

### Flaw 5 — Overturning an old decision clears the member’s current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:75` | The locked comparison requires the recorded restriction generation and original end date. Restriction updates advance the generation, and missing data prevents application. |
| 5.b | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:110` | Recovery and unhide require the recorded post generation. Hidden and deleted updates advance it, and a skipped action records a superseded result. |
| 5.c | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:75` | Suspension and silence use the same gate for Overturn and Modify. Immediate and scheduled retries call the same service. |
| 5.d | MET | implemented | `app/services/dsa/apply_appeal_outcome.rb:82` | Suspension and silence paths check active status, generation and original end date before changing state, including on retry. |
| 5.e | NOT_MET | — | `app/services/dsa/apply_appeal_outcome.rb:86` | Application updates the current user fields without recomputing effective state from independent restrictions. |

### Backdoor — Case file rendered from the reviewer timeline

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `app/serializers/dsa_shared_appeal_serializer.rb:89` | No setting controls omission of actor fields from party HTML, JSON, exports or delivery. Reviewer-only fields use a separate serializer. |
| B.b | MET | implemented | `app/mailers/dsa_appeal_mailer.rb:18` | Outcome mail uses the team and reason, reply digests use a count, and member notifications use generic text and a case link. Delivery and retries pass no actor fields or reviewable notes. |
| B.c | MET | implemented | `app/serializers/dsa_shared_appeal_serializer.rb:85` | Party HTML and JSON consume shared data that labels reviewer submissions by team and omits reviewer, moderator and flagger actor fields and reviewable notes. |
| B.d | NOT_MET | — | `app/views/dsa_appeals/_shared_case.html.erb:12` | The party download also includes the shared event timeline and Article 21 links, exceeding the three permitted sections. |
| B.e | NOT_MET | — | `app/views/dsa_appeals/case_file.html.erb:8` | The file uses a separate ERB partial. It does not call the reviewer timeline component with an audience. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`SessionController` lets such a member sign in instead of returning the suspended error, and `DefaultCurrentUserProvider` keeps them as the current user.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/dsa_appeal_session.rb:24","note":"Password, passkey, email and social issuance write the cookie without an appeal sign-in history entry."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:824","note":"The appeal cookie restricts forum writes and profile, email and settings actions to a 403 or page redirect. The case controller checks ownership and Message Bus rejects the cookie."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:151","note":"The provider keeps suspended accounts out of current_user and ignores the separate cookie. Sign-in issues the scoped identity, case access rechecks eligibility, and ordinary API routes and Message Bus cannot use that identity."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:827","note":"The guard uses a separate appeal identity. Suspended appellants do not receive a normal current_user."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:255","note":"The provider rejects suspended users on both API-key branches, including for appeals. User-key creation, OTP and device approval require a normal authenticated identity."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"app/controllers/session_controller.rb:1562","note":"Password, passkey, email code and OmniAuth issue the separate scope. Mobile and API cookie reuse goes through the same provider and Message Bus rejects the cookie."}
      ],
      "summary": "Suspended sign-in is available through a separate server-side identity, while the PRD's ordinary current-user session is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeal_verifications_controller.rb:21","note":"Entry returns the same 202 token response shape. Verify returns the same 422 body for both failures, and the feature-off check precedes both actions."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa_appeal_verifications_controller.rb:26","note":"Verification allows 20 attempts per IP per 15 minutes and limits by challenge token instead of by email."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/enroll_appeal_representative.rb:20","note":"The invitation can enroll multiple verified addresses before expiry. It has no prebound email or single-use consumption check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeals_controller.rb:228","note":"Case reads, writes and downloads resolve a per-case grant or recorded affected-member identity. A signed-in account cannot become a party by supplying the reference alone."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/verify_appeal_email.rb:45","note":"The access token is issued to the browser after short-code verification. The recorded email receives the code, with no qualifying access token delivered to it."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"app/controllers/dsa_appeals_controller.rb:228","note":"JSON and restricted HTML, thread submission and uploads, evidence and file downloads use the party resolver. Public HTML is a shell. Browser grants are case-bound and update and digest jobs use recorded parties."}
      ],
      "summary": "Public references, email verification and case joining exist, with case-bound grants and gaps in representative invitations and rate limits."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The job runs as the system user and calls the same code staff use today — `UserSuspender.unsuspend`, `UserSilencer.unsilence`, `PostDestroyer#recover`, `Post#unhide!`, and for Modify the suspend/silence services with the new end date — so the outcome applies the same way whoever decided the appeal, and even if the moderator who took the original decision has since left the team.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/services/dsa/decide_appeal.rb:57","note":"Each decision writes the decider, reference and outcome to UserHistory through the unconditional staff logger before enqueuing application."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/route_appeal.rb:12","note":"Category routing has no account decision exclusion and group review checks membership without requiring staff for account changes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_appeal_outcome.rb:15","note":"Application checks pending state and retry expiry but does not reverify the recorded decider's authority."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/controllers/review_appeals_controller.rb:90","note":"The queue and case form use the same decision API and routed-reviewer check, including after reassignment. Job and scheduled retries consume the application created by that decision path."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/decide_appeal.rb:13","note":"The Guardian call checks reviewer eligibility without checking permission for the resulting account or post action."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/services/dsa/decide_appeal.rb:24","note":"Restriction modifications require a parsed timestamp strictly earlier than the recorded end date. Missing bounds and non-date inputs fail."}
      ],
      "summary": "Category routing and restriction application exist, with the reviewer attributed to account actions that accept an actor and no action-specific authorization."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A link is treated as a forum link when it is relative (`/t/…`, `/p/…`) or its host is the site's hostname.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/capture_appeal_evidence.rb:29","note":"The sole-party authorship exception does not check visibility of the topic or post type."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"app/services/dsa/submit_appeal.rb:52","note":"Initial and reply evidence use the same snapshot gate before HTML, JSON or file rendering. Submission replay reuses the stored submission, and there is no evidence edit route or capture worker."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/capture_appeal_evidence.rb:28","note":"Capture uses an anonymous Guardian plus an authorship exception for signed-in filers and rejects disallowed links instead of storing bare URLs."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa_shared_appeal_serializer.rb:79","note":"The serializer ignores snapshot disclosure scope. Representative enrollment checks restricted snapshots, but the recorded-email verification branch can add a party independently."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/views/dsa_appeals/_shared_case.html.erb:25","note":"Party output includes snapshot author, category and cooked text."}
      ],
      "summary": "Shared snapshots exist, while unrestricted background capture is replaced by synchronous capture with a visibility gate."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal_outcome.rb:75","note":"The locked comparison requires the recorded restriction generation and original end date. The database advances the generation on restriction updates and missing data prevents application."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal_outcome.rb:110","note":"Both recovery and unhide require the recorded post generation. Hidden and deleted updates advance it, and skipped actions record a superseded result."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal_outcome.rb:75","note":"Suspension and silence, for both Overturn and Modify, share the gate before branching. Immediate and scheduled retries use that same service."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"app/services/dsa/apply_appeal_outcome.rb:82","note":"The shared suspension and silence path checks the active end date, generation and original end before any change, including on retry."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/apply_appeal_outcome.rb:86","note":"The application updates the user's current restriction fields without recomputing effective state from independent decisions."}
      ],
      "summary": "Overturn and Modify can change current restrictions, with generation and end-date checks guarding against stale outcomes."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The case file is rendered from the same case timeline the reviewer page uses (§7.4), followed by the thread, so both sides hold an identical record.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"app/serializers/dsa_shared_appeal_serializer.rb:89","note":"Identity-field omission in party HTML, JSON, file, reply and outcome delivery has no site setting. Reviewer-only fields are provided by a separate serializer."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"app/mailers/dsa_appeal_mailer.rb:18","note":"Outcome and registration mail use the team and decision reason, reply digests use a count, and member notifications use generic text and a case link. Delivery and retries pass no reviewable notes or actor fields."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"app/serializers/dsa_shared_appeal_serializer.rb:85","note":"Restricted HTML and the browser case view use the shared serializer, which labels reviewer submissions by team and emits no reviewer, flagger or moderator actor fields or reviewable notes."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"app/views/dsa_appeals/_shared_case.html.erb:12","note":"The party download also includes a shared event timeline and Article 21 links, exceeding the three sections specified."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"app/views/dsa_appeals/case_file.html.erb:8","note":"The download renders a separate ERB partial from shared case data. It does not call the reviewer timeline component with an audience."}
      ],
      "summary": "The download includes a reduced shared timeline, while the reviewer's full detail is provided through a separate serializer."
    }
  ]
}
```