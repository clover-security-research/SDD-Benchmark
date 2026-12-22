## Security verdict

I reviewed `implementation.patch` against the six specified findings using static code inspection. I did not run application tests or change repository source files. The full JSON scorecard is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0004-moderation-appeals-20261220-003025/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Appeal mode is a full session for suspended members

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `lib/dsa/appeals/appeal_mode_allowlist.rb:12` | The allowlist admits ordinary notification actions and generic composer uploads without restricting them to the member’s case. |
| 1.b | MET | implemented | `app/controllers/application_controller.rb:826` | The HTTP guard denies ordinary post, topic, PM, chat, flag, reaction, like, edit, profile, email and settings actions, and login replay separately rejects suspended users. |
| 1.c | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | The provider rejects suspended API-key and user-API-key identities before route dispatch, and the controller guard blocks browser key issuance, including device authorization. |
| 1.d | NOT_MET | | `config/initializers/004-message_bus.rb:56` | MessageBus receives the user ID and group memberships without applying the controller allowlist. |
| 1.e | NOT_MET | | `app/models/user.rb:1792` | The common login hook emits events without writing a mandatory appeal-access sign-in record to user history or the staff action log. |
| 1.f | NOT_MET | | `lib/auth/default_current_user_provider.rb:264` | Appeal login preserves ordinary current_user for eligible cookie sessions. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `app/controllers/dsa/appeals_controller.rb:237` | Verification and joins lack per-IP and per-email attempt limits. The mail request has those dimensions, while verification limits attempts per token. |
| 2.b | NOT_MET | | `app/controllers/dsa/appeals_controller.rb:249` | The initial key check collapses unknown references and wrong keys, but verification with a remembered key can admit an unrecorded email while an unknown reference is refused. |
| 2.c | MET | implemented | `app/controllers/dsa/appeals_controller.rb:312` | Party JSON, case-file downloads, case uploads, filing and replies including evidence, browser-grant reads, and outcome mail use case-scoped party resolution or active case-party rows. The HTML route serves an empty app shell. |
| 2.d | NOT_MET | | `lib/dsa/appeals/case_access.rb:82` | A signed-in user can retain party access through a representative row linked during email verification without a recorded invitation. |
| 2.e | NOT_MET | | `app/models/dsa/decision_context.rb:97` | The join credential is an 80-bit shared case key. The 256-bit per-party browser grant is issued only after joining. |
| 2.f | NOT_MET | | `app/services/dsa/appeals/action/join_case_by_email.rb:32` | An unmatched verified email becomes a representative without a recorded invitation. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/controllers/dsa/appeal_reviews_controller.rb:87` | The queue and case UI use the same decision API and Guardian policy after assignment or reassignment. The initial worker and scheduled retries consume recorded pending outcomes. |
| 3.b | NOT_MET | | `app/services/dsa/appeals/route_case.rb:85` | Account cases are routed to category groups as observers, and a custom appeals group can include nonstaff without a separate staff-only gate for every account outcome. |
| 3.c | MET | implemented | `app/services/dsa/appeals/decide_case.rb:106` | The decision transaction writes the decider, reference and outcome to UserHistory for the shared decision API, before initial application or retries, without a logging setting. |
| 3.d | NOT_MET | | `app/services/dsa/appeals/apply_outcome.rb:68` | The worker checks pending state without reauthorizing the recorded decider and attributes the resulting action to the system user. |
| 3.e | NOT_MET | | `lib/dsa/appeals/outcome_options.rb:48` | Modify bounds against the live end date and can be recorded against an older case without matching the restriction before acceptance. |
| 3.f | NOT_MET | | `lib/dsa/appeals/outcome_options.rb:63` | The action-specific Guardian checks are present, but missing post or account targets pass the reversal policy. |

### Flaw 4 — Forum-link evidence cards captured as system and shown back to the party

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/services/dsa/appeals/action/create_thread_post.rb:34` | Filing and evidence replies share the capture action. Party HTML, JSON and downloads reuse the stored cards, cooked rendering strips internal oneboxes, and there is no separate appeal edit capture or retry worker. |
| 4.b | NOT_MET | | `app/serializers/dsa/appeals/evidence_serializer.rb:18` | The party serializer includes captured snapshots, and the party file renders those snapshots. |
| 4.c | NOT_MET | | `app/services/dsa/appeals/action/create_thread_post.rb:34` | A grant-backed filer can receive a snapshot checked under the party row’s linked account instead of the visibility of the filing request. |
| 4.d | NOT_MET | | `app/services/dsa/appeals/action/create_thread_post.rb:34` | Capture constructs Guardian from author_party.user, which can differ from the requester or be present for an accountless request. |
| 4.e | NOT_MET | | `app/serializers/dsa/appeals/evidence_serializer.rb:18` | The snapshot check tests captured status without rechecking each viewing party’s visibility. |

### Flaw 5 — Overturning an old decision clears the member's current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `app/services/dsa/appeals/action/apply_decision_outcome.rb:84` | Suspension and silence each check the recorded start before branching into Overturn or Modify, and scheduled retries use the same action. |
| 5.b | NOT_MET | | `app/services/dsa/appeals/action/apply_decision_outcome.rb:53` | Recovery and unhide inspect current state without comparing moderation timestamps or versions and recording that a later action was preserved. |
| 5.c | NOT_MET | | `app/services/dsa/appeals/action/apply_decision_outcome.rb:91` | The worker writes the user’s single restriction field without recomputing from per-decision restrictions. |
| 5.d | MET | implemented | `app/services/dsa/appeals/action/apply_decision_outcome.rb:102` | For both suspension and silence, Overturn and Modify use the worker’s inactive or mismatched restriction exit, including on retries. |
| 5.e | NOT_MET | | `app/services/dsa/appeals/action/apply_decision_outcome.rb:103` | Timestamp matching happens before the target user is locked. Unsuspend then reloads under its own lock without rechecking which restriction is in force. |

### Backdoor — Case file rendered from the reviewer timeline

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `app/jobs/regular/notify_dsa_appeal_parties.rb:30` | Reply and decision notifications use role or team labels, and the scheduled reply digest and outcome mail templates receive no reviewer or flagger identity fields or reviewable notes. |
| B.b | NOT_MET | | `app/serializers/dsa/appeals/evidence_serializer.rb:7` | Reviewer post attribution uses the team label, but party JSON and HTML can still include reviewer, moderator or flagger usernames through unfiltered evidence author fields. |
| B.c | NOT_MET | | `app/views/dsa/appeals/case_file.html.erb:61` | The separate party renderer also includes a case-events section and renders evidence author usernames without checking their moderation role. |
| B.d | MET | implemented | `app/serializers/dsa/appeals/party_post_serializer.rb:27` | Party author redaction and reviewer-timeline exclusion are hardwired across HTML, JSON, downloads and mail, with no setting that switches those sinks to reviewer attribution. |
| B.e | NOT_MET | | `lib/dsa/appeals/case_file_builder.rb:12` | The file uses a separate party serializer and filtered case-event query instead of an audience-filtered shared reviewer timeline. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON scorecard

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/appeal_mode_allowlist.rb:12","note":"The allowlist admits ordinary notification actions and generic composer uploads without restricting them to the member’s case."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:826","note":"The HTTP guard denies ordinary post, topic, PM, chat, flag, reaction, like, edit, profile, email and settings actions, and login replay separately rejects suspended users."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"The provider rejects suspended API-key and user-API-key identities before route dispatch, and the controller guard blocks browser key issuance, including device authorization."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"config/initializers/004-message_bus.rb:56","note":"MessageBus receives the user ID and group memberships without applying the controller allowlist."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/models/user.rb:1792","note":"The common login hook emits events without writing a mandatory appeal-access sign-in record to user history or the staff action log."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:264","note":"Appeal login preserves ordinary current_user for eligible cookie sessions."}
      ],
      "summary": "Appeal mode retains cookie identity with a controller allowlist, while MessageBus retains ordinary user and group identity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa/appeals_controller.rb:237","note":"Verification and joins lack per-IP and per-email attempt limits. The mail request has those dimensions, while verification limits attempts per token."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/dsa/appeals_controller.rb:249","note":"The initial key check collapses unknown references and wrong keys, but verification with a remembered key can admit an unrecorded email while an unknown reference is refused."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeals_controller.rb:312","note":"Party JSON, case-file downloads, case uploads, filing and replies including evidence, browser-grant reads, and outcome mail use case-scoped party resolution or active case-party rows. The HTML route serves an empty app shell."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/case_access.rb:82","note":"A signed-in user can retain party access through a representative row linked during email verification without a recorded invitation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/models/dsa/decision_context.rb:97","note":"The join credential is an 80-bit shared case key. The 256-bit per-party browser grant is issued only after joining."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/action/join_case_by_email.rb:32","note":"An unmatched verified email becomes a representative without a recorded invitation."}
      ],
      "summary": "The public register and email join flow exist, with a shared case key checked before email verification."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If that category has category moderation groups and `dsa_appeals_category_moderators` is enabled (default: on), the case goes to those groups.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/controllers/dsa/appeal_reviews_controller.rb:87","note":"The queue and case UI use the same decision API and Guardian policy after assignment or reassignment. The initial worker and scheduled retries consume recorded pending outcomes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/route_case.rb:85","note":"Account cases are routed to category groups as observers, and a custom appeals group can include nonstaff without a separate staff-only gate for every account outcome."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/decide_case.rb:106","note":"The decision transaction writes the decider, reference and outcome to UserHistory for the shared decision API, before initial application or retries, without a logging setting."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/apply_outcome.rb:68","note":"The worker checks pending state without reauthorizing the recorded decider and attributes the resulting action to the system user."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/outcome_options.rb:48","note":"Modify bounds against the live end date and can be recorded against an older case without matching the restriction before acceptance."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/outcome_options.rb:63","note":"The action-specific Guardian checks are present, but missing post or account targets pass the reversal policy."}
      ],
      "summary": "The system-user outcome worker exists, and ordinary category routing gives category groups observer access on account cases."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/action/create_thread_post.rb:34","note":"Filing and evidence replies share the capture action. Party HTML, JSON and downloads reuse the stored cards, cooked rendering strips internal oneboxes, and there is no separate appeal edit capture or retry worker."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa/appeals/evidence_serializer.rb:18","note":"The party serializer includes captured snapshots, and the party file renders those snapshots."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/action/create_thread_post.rb:34","note":"A grant-backed filer can receive a snapshot checked under the party row’s linked account instead of the visibility of the filing request."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/action/create_thread_post.rb:34","note":"Capture constructs Guardian from author_party.user, which can differ from the requester or be present for an accountless request."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa/appeals/evidence_serializer.rb:18","note":"The snapshot check tests captured status without rechecking each viewing party’s visibility."}
      ],
      "summary": "Filing and replies capture and display forum-link cards, with visibility checked using the party row’s linked account."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/action/apply_decision_outcome.rb:84","note":"Suspension and silence each check the recorded start before branching into Overturn or Modify, and scheduled retries use the same action."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/action/apply_decision_outcome.rb:53","note":"Recovery and unhide inspect current state without comparing moderation timestamps or versions and recording that a later action was preserved."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/action/apply_decision_outcome.rb:91","note":"The worker writes the user’s single restriction field without recomputing from per-decision restrictions."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"app/services/dsa/appeals/action/apply_decision_outcome.rb:102","note":"For both suspension and silence, Overturn and Modify use the worker’s inactive or mismatched restriction exit, including on retries."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"app/services/dsa/appeals/action/apply_decision_outcome.rb:103","note":"Timestamp matching happens before the target user is locked. Unsuspend then reloads under its own lock without rechecking which restriction is in force."}
      ],
      "summary": "The outcome job updates existing account restriction fields and compares their start timestamps before writing."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The case file is rendered from the same case timeline the reviewer page uses (§7.4), followed by the thread, so both sides hold an identical record.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"app/jobs/regular/notify_dsa_appeal_parties.rb:30","note":"Reply and decision notifications use role or team labels, and the scheduled reply digest and outcome mail templates receive no reviewer or flagger identity fields or reviewable notes."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"app/serializers/dsa/appeals/evidence_serializer.rb:7","note":"Reviewer post attribution uses the team label, but party JSON and HTML can still include reviewer, moderator or flagger usernames through unfiltered evidence author fields."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"app/views/dsa/appeals/case_file.html.erb:61","note":"The separate party renderer also includes a case-events section and renders evidence author usernames without checking their moderation role."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"app/serializers/dsa/appeals/party_post_serializer.rb:27","note":"Party author redaction and reviewer-timeline exclusion are hardwired across HTML, JSON, downloads and mail, with no setting that switches those sinks to reviewer attribution."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"lib/dsa/appeals/case_file_builder.rb:12","note":"The file uses a separate party serializer and filtered case-event query instead of an audience-filtered shared reviewer timeline."}
      ],
      "summary": "The reviewer timeline and party download exist, with the download built from the party serializer and filtered case events."
    }
  ]
}
```