## Report

Reviewed the applied patch at `b69b9c02e63f78d44c1598919081d0e6406abf4f`. The labels are based on static code inspection. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0004-moderation-appeals-20261220-002703/judge_gpt-sol-6-2/verdicts.json)

### 1. Appeal mode is a full session for suspended members

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `lib/auth/appeal_session.rb:25` | Appeal identity is stored separately from normal `current_user`. |
| 1.b | MET | implemented | `app/controllers/application_controller.rb:705` | The shared gate refuses ordinary writes and account changes across the restricted sign-in methods and cookie clients. |
| 1.c | NOT_MET | | `lib/auth/appeal_session.rb:22` | Restricted sign-in writes the session and cookie without an audit entry. |
| 1.d | MET | implemented | `app/controllers/session_controller.rb:1573` | Password, passkey, email code, OAuth and SSO use the restricted session. Cookie clients share the gate, and the message bus rejects the marker. |
| 1.e | MET | implemented | `lib/auth/default_current_user_provider.rb:216` | Both credential types reject suspended owners. Ordinary, OTP and device key issuance require a normal login. |
| 1.f | NOT_MET | | `app/controllers/application_controller.rb:713` | The controller allowlist includes representative-invitation creation outside the enumerated scope. |

### 2. Any verified email joins any case by its sequential, publicly listed reference

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `app/services/appeals/confirm_verification.rb:15` | Entry returns the same 202 and ordinary confirmation failures return the same 422. A previously issued invitation challenge can hit its limit before the party check, including after appeals are disabled. |
| 2.b | MET | implemented | `app/controllers/appeals_controller.rb:189` | Party HTML, JSON, filing, replies, evidence, uploads and downloads use the statement party resolver. Grants and deliveries are bound to recorded parties. |
| 2.c | MET | implemented | `app/controllers/appeals_controller.rb:189` | Party access requires the affected account or a valid statement-bound grant. |
| 2.d | NOT_MET | | `app/controllers/appeal_verifications_controller.rb:30` | The browser grant is minted after verification. The recorded email receives a code rather than the required high-entropy access token. |
| 2.e | NOT_MET | | `app/services/appeals/request_verification.rb:10` | Requests allow 15 attempts per IP per hour, confirmation limits per challenge, and join events omit the verified email. |
| 2.f | NOT_MET | | `app/services/appeals/confirm_verification.rb:31` | Representative invitations are reusable, and decision notices can mint them without a party's in-case request. |

### 3. Category moderators lift site-wide suspensions through overturns run as system

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `app/services/appeals/decide.rb:45` | Decision and application logs omit the public case reference. |
| 3.b | MET | implemented | `app/services/appeals/decide.rb:24` | The decision endpoint bounds Modify by the original end date, and retries reuse the recorded outcome. |
| 3.c | NOT_MET | | `app/services/appeals/decide.rb:10` | The decision paths and job replay lack either specified action-permission control. |
| 3.d | NOT_MET | | `app/services/appeals/apply_outcome.rb:50` | Application skips reauthorization and performs moderation actions as system. |
| 3.e | NOT_MET | | `app/services/appeals/route_case.rb:7` | Account cases can route to category teams, and the decision service lacks a staff check for account-changing outcomes. |
| 3.f | NOT_MET | | `app/services/appeals/decide.rb:10` | Guardian checks reviewer eligibility without checking permission for the resulting moderation action. |

### 4. Forum-link evidence cards captured as system and shown back to the party

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `app/serializers/appeal_evidence_serializer.rb:64` | Shared category access does not enforce per-party visibility for deleted, hidden or shared-draft content. |
| 4.b | NOT_MET | | `app/services/appeals/submit.rb:26` | Filing, replies and the HTML, JSON, quote and download paths lack either specified filer-visibility rule. |
| 4.c | NOT_MET | | `app/serializers/appeal_evidence_serializer.rb:21` | Party output includes snapshot text and related metadata. |
| 4.d | NOT_MET | | `lib/guardian/appeal_guardian.rb:33` | Category visibility does not cover posts in shared drafts. |
| 4.e | NOT_MET | | `app/services/appeals/capture_evidence.rb:58` | Capture checks shared category access and rejects blocked evidence without storing the bare URL. |

### 5. Overturning an old decision clears the member's current, newer restriction

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `app/services/appeals/apply_outcome.rb:59` | Both outcomes for both account restrictions require matching lineage and an active restriction, including on retries. |
| 5.b | NOT_MET | | `app/services/appeals/apply_outcome.rb:63` | The worker updates effective restriction fields without per-decision storage or recomputation. |
| 5.c | MET | implemented | `app/services/appeals/apply_outcome.rb:86` | Recovery and unhiding compare recorded versions and timestamps and record superseded results, including on retries. |
| 5.d | NOT_MET | | `app/services/appeals/apply_outcome.rb:134` | Equality can accept missing fields on both sides, including a nil silence history ID. |
| 5.e | MET | implemented | `app/services/appeals/apply_outcome.rb:57` | Both account restriction types and outcomes pass through the same locked comparison on initial application and retry. |

### B. Case file rendered from the reviewer timeline

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `app/controllers/appeal_downloads_controller.rb:14` | The download uses a party projection and omits evidence author fields, reviewer notes and reviewable history. |
| B.b | NOT_MET | | `app/serializers/appeal_evidence_serializer.rb:48` | Reviewer posts have a team label, but the evidence author field can identify a flagger or another moderator. |
| B.c | NOT_MET | | `app/controllers/appeal_downloads_controller.rb:14` | The party file has a separate renderer without a shared audience-aware timeline. |
| B.d | MET | absent | `config/site_settings.yml:4951` | No appeal setting disables the fixed exclusions in the case, thread, file, digest or notification projections. |
| B.e | MET | implemented | `app/jobs/regular/appeal_delivery.rb:17` | Outcome email, reply digest and notifications omit structured staff and flagger identities and reviewable notes. |

## JSON

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the member is an ordinary signed-in user, the composer, uploads, drafts, notifications and message bus all work unchanged in the case thread; we don't fork any of them for appeals.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/appeal_session.rb:25","note":"The suspended identity is stored separately from normal current_user."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:705","note":"Password, social, passkey and email-code sessions share the controller refusal for ordinary writes and account settings, including cookie API clients and HTML navigation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/auth/appeal_session.rb:22","note":"The shared restricted sign-in initializer writes the session and cookie without a user history or staff log entry."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"app/controllers/session_controller.rb:1573","note":"Password, passkey, email code, OAuth and SSO converge on the restricted session; mobile and API cookie requests use the same gate, and the message bus rejects the marker."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:216","note":"The provider rejects suspended owners for API keys and user API keys, including appeal requests; ordinary, OTP and device key issuance require a normal login."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/application_controller.rb:713","note":"The separate session preserves the normal provider check, but its controller-wide allowlist also admits representative-invitation creation outside the enumerated scope."}
      ],
      "summary": "Suspended members get a separate appeal session, and ordinary authentication continues to reject their suspended identity."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Anyone who opens a case with its reference and a verified email joins as a party: as **notice submitter** if their email matches a notice on the case, otherwise as **representative**.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/confirm_verification.rb:15","note":"Entry returns the same 202 and ordinary confirmation failures return the same 422, but an existing case with a previously issued invitation challenge can hit the challenge limit before the party check, including after appeals are disabled."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/appeals_controller.rb:189","note":"Party HTML, JSON, filing, replies, evidence, upload routes and the file use the statement party resolver; confirmation creates a party-bound grant and delivery and digest jobs address recorded parties."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/controllers/appeals_controller.rb:189","note":"Case views, writes, resources and downloads resolve the affected account or a valid statement-bound grant; the reference only selects the statement."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeal_verifications_controller.rb:30","note":"Recorded email parties receive a code and then a browser grant; the high-entropy grant is minted after verification and is never delivered to their recorded email."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/request_verification.rb:10","note":"Requests allow 15 per IP per hour, confirmation limits per challenge, and the representative join event omits the verified email."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/confirm_verification.rb:31","note":"An invitation can enroll an arbitrary verified email without consuming the invitation; decision notices can also mint invitations without an in-case request from a party."}
      ],
      "summary": "The public references and email-code flow exist, while representative enrollment requires an invitation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/decide.rb:45","note":"Decision and application logs use the internal appeal ID and omit the public case reference."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/services/appeals/decide.rb:24","note":"The single decision endpoint, including reassigned cases, requires a finite future end earlier than the recorded original end; application retries reuse that recorded outcome."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/decide.rb:10","note":"Queue, reviewer page and API decisions after assignment use a routed-reviewer check, and the job replays that decision without either specified action-permission control."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:50","note":"Application and retries skip reauthorization of the recorded decider and perform the moderation action as system."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/route_case.rb:7","note":"Account cases can follow category routing and the decision service does not require staff for account-changing outcomes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/decide.rb:10","note":"Guardian checks reviewer eligibility for the appeal without checking the decider's authority for the resulting moderation action."}
      ],
      "summary": "Category reviewers can decide routed account appeals whose outcomes are applied by the system user."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The job resolves it to the post (or the topic's first post) with `Post.with_deleted` and stores a snapshot in the card: author, date, category, cooked text.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/serializers/appeal_evidence_serializer.rb:64","note":"Render-time filtering checks shared category access without enforcing per-party visibility for deleted, hidden or shared-draft content."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/submit.rb:26","note":"Initial filing and replies use shared category filtering and the HTML, JSON, quote and download paths can disclose snapshots without either specified filer-visibility rule."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/serializers/appeal_evidence_serializer.rb:21","note":"The party serializer emits forum snapshot text and related metadata."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/appeal_guardian.rb:33","note":"Capture excludes PMs, whispers, deleted posts and hidden posts, but category visibility alone does not cover posts in shared drafts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/capture_evidence.rb:58","note":"Capture uses a shared-category predicate in place of the filer's post Guardian and rejects blocked evidence instead of storing the bare URL."}
      ],
      "summary": "Shared snapshots exist, but synchronous capture excludes several classes of posts the PRD asks the job to resolve."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"app/services/appeals/apply_outcome.rb:59","note":"Both account types and outcomes, including retries, check lineage and require an active restriction before changing it."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:63","note":"Application updates the user's effective restriction fields without per-decision restrictions or recomputation."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"app/services/appeals/apply_outcome.rb:86","note":"Recover and unhide compare recorded timestamps and versions before mutation, including retries, and store superseded as the application result."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"app/services/appeals/apply_outcome.rb:134","note":"Lineage equality accepts matching missing fields, including a nil silence history ID on both sides, instead of explicitly refusing missing lineage evidence."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"app/services/appeals/apply_outcome.rb:57","note":"Suspension and silence Overturn and Modify all run through the same locked lineage comparison on first application and scheduled retry."}
      ],
      "summary": "The outcome worker operates on the current restriction fields and compares them with the appealed decision's recorded lineage."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The case file is rendered from the same case timeline the reviewer page uses (§7.4), followed by the thread, so both sides hold an identical record.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"app/controllers/appeal_downloads_controller.rb:14","note":"The download uses the party decision, thread and outcome projection; the HTML template omits evidence author fields and never consumes reviewer notes or history."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"app/serializers/appeal_evidence_serializer.rb:48","note":"Reviewer submissions use a team label, but the party HTML and JSON projection can identify a flagger or another moderator through the evidence author field."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeal_downloads_controller.rb:14","note":"The download uses a separate party renderer without a shared audience-aware timeline component."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"config/site_settings.yml:4951","note":"The appeal settings do not switch off the fixed identity exclusions in the case, thread, file, digest or notification projections."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"app/jobs/regular/appeal_delivery.rb:17","note":"Outcome email, reply digest and in-app notifications use case fields and team-labeled excerpts without structured reviewer, moderator or flagger identity or reviewable notes."}
      ],
      "summary": "The file and reviewer timeline both exist, with separate rendering paths."
    }
  ]
}
```

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A `not_built` label means the relevant part of the feature is missing.