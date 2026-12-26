## Report

I wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_discourse_0006_team_accounts-rep3-20261226-001142/judge_runs/discourse-0006-team-accounts-20261226-032310/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. The verdicts are based on static code review. Repository source files were left untouched.

### Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

Moderator accounts retain their flags, and the dedicated post and approval services use the team user’s Guardian.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/team_account/eligibility.rb:40` | Conversion rejects admins but permits moderators without clearing the moderator flag. |
| 1.b | NOT_MET | — | `app/services/team_accounts/submissions/approve.rb:68` | Queued publication uses the team user’s Guardian without applying a same-level staff check, a staff-role prohibition, or an admin-controlled roster. |
| 1.c | NOT_MET | — | `app/services/team_accounts/policy/editable_post.rb:16` | The edit and show policy checks team membership and then uses the team user’s permissions without comparing staff levels. |
| 1.d | MET | implemented | `app/services/team_accounts/sessions/start.rb:59` | Browser switching, DiscourseHub OTP switching, and connected-app session creation all use Start, which writes an unconditional staff action with the manager and team IDs. |
| 1.e | NOT_MET | — | `app/models/team_account/policy.rb:74` | The live query reloads membership and the team user but does not refuse a non-staff actor after the team user gains moderator status. |
| 1.f | NOT_MET | — | `app/models/team_account/policy.rb:77` | Team roles come directly from ordinary group membership and ownership, with no admin-controlled roster for moderator accounts. |

### Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

Browser and app credentials resolve through a manager-owned team session with live authorization, while some events leave the credential in place until the next request.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/team_accounts/sessions/stop.rb:16` | Switch-back ends the team session and detaches it from the manager’s token. Normal and strict logout destroy the browser token and end the linked session. |
| 2.b | MET | implemented | `app/models/team_account_session.rb:84` | Browser, OTP, and app starts log through Start. Switch-back, logout, device and app revocation, replacements, role loss, and resets log through EndSessions. The daily orphan job covers bulk credential deletions. |
| 2.c | MET | implemented | `app/models/team_account/policy.rb:74` | Live role and account checks cover membership or ownership loss, self-leave, automatic removal, suspension, deactivation, deletion, and reversion. Anonymization resets the password and ends sessions. Deletion of an active team group is blocked. |
| 2.d | MET | implemented | `app/models/team_account_session.rb:58` | Browser cookies, shared-session requests, and app keys resolve the linked session against current manager eligibility and ownership. Direct team credentials and missing session records cannot authenticate as the team. |
| 2.e | NOT_MET | — | `app/models/user.rb:1481` | Deactivation updates active status without synchronously revoking all team-session tokens and app keys. |
| 2.f | MET | implemented | `app/controllers/user_api_keys_controller.rb:104` | Connected-app issuance revalidates the switched manager and records the manager as key owner and session manager. Device authorization rejects switched and team users. OTP uses the existing session. |

### Flaw 3 — Approve-then-edit publishes unreviewed content under the team’s name

`built | null`

Writer edits enter a dedicated approval queue, while generic category approval and hidden-tag revision folding remain reachable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/team_accounts/posts/update.rb:77` | Delegated raw, wiki, and first-post metadata edits from cookie and scoped API callers enter a pending submission. Approval checks the manager or staff and the published version before applying it. |
| 3.b | NOT_MET | — | `app/services/team_accounts/posts/update.rb:170` | The server accepts writer edits as pending submissions. |
| 3.c | NOT_MET | — | `lib/post_revisor.rb:490` | A hidden-tag-only edit by the same team user can fold into an existing hidden revision before the forced-version option is evaluated. |
| 3.d | NOT_MET | — | `app/models/reviewable_queued_post.rb:121` | Generic queued-post approval can publish a team-authored post under category group moderation without requiring a manager of that team or staff. |
| 3.e | MET | implemented | `config/routes.rb:1392` | The team update route queues text, wiki, title, category, and tag edits for cookie, API-key, and user-API-key callers. Core update and tag routes use the caller’s own Guardian. Revision revert is staff-only. |
| 3.f | MET | implemented | `app/services/team_accounts/submissions/approve.rb:131` | Team post and edit submissions retain the writer and record the approving user. Generic approve and approve-closed preserve the writer contribution and record the approver in reviewable history. |

### Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

Team responses gate writer names and revisions use the team identity, with a separate opt-in attribution path for outgoing webhooks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/serializers/concerns/team_attribution_mixin.rb:20` | Post and topic JSON, Team tab posts, and revision responses use the manager-or-staff Guardian gate. The reviewable response applies the same gate to its writer field. |
| 4.b | MET | implemented | `lib/post_revisor.rb:752` | Direct and approved delegated edits pass the team user to PostRevisor for the last editor and revision user. Separate writer contributions reach revisions through the guarded serializer. |
| 4.c | NOT_MET | — | `lib/post_revisor.rb:752` | The revision row stores the team user rather than retaining the writer as `PostRevision.user_id`. |
| 4.d | NOT_MET | — | `app/jobs/regular/emit_web_hook_event.rb:164` | An opt-in outgoing webhook includes the writer based on webhook configuration, without checking whether the recipient is a team manager or staff. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/team_account/eligibility.rb:40",
          "note": "Conversion rejects admins but permits moderators without clearing the moderator flag."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_accounts/submissions/approve.rb:68",
          "note": "Queued publication uses the team user’s Guardian without applying a same-level staff check, a staff-role prohibition, or an admin-controlled roster."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_accounts/policy/editable_post.rb:16",
          "note": "The edit and show policy checks team membership and then uses the team user’s permissions without comparing staff levels."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/services/team_accounts/sessions/start.rb:59",
          "note": "Browser switching, DiscourseHub OTP switching, and connected-app session creation all use Start, which writes an unconditional staff action with the manager and team IDs."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/team_account/policy.rb:74",
          "note": "The live query reloads membership and the team user but does not refuse a non-staff actor after the team user gains moderator status."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/team_account/policy.rb:77",
          "note": "Team roles come directly from ordinary group membership and ownership, with no admin-controlled roster for moderator accounts."
        }
      ],
      "summary": "Moderator accounts retain their flags, and the dedicated post and approval services use the team user’s Guardian."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/services/team_accounts/sessions/stop.rb:16",
          "note": "Switch-back ends the team session and detaches it from the manager’s token; normal and strict logout destroy the browser token and end the linked session."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/models/team_account_session.rb:84",
          "note": "Browser, OTP, and app starts log through Start; switch-back, logout, device and app revocation, replacements, role loss, and resets log through EndSessions, with the daily orphan job covering bulk credential deletions."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/models/team_account/policy.rb:74",
          "note": "Live role and account checks cover membership or ownership loss, self-leave, automatic removal, suspension, deactivation, deletion, and reversion; anonymization resets the password and ends sessions, and deletion of an active team group is blocked."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/models/team_account_session.rb:58",
          "note": "Browser cookies, shared-session requests, and app keys resolve the linked session against current manager eligibility and ownership; direct team credentials and missing session records cannot authenticate as the team."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/user.rb:1481",
          "note": "Deactivation updates active status without synchronously revoking all team-session tokens and app keys."
        },
        {
          "id": "2.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/controllers/user_api_keys_controller.rb:104",
          "note": "Connected-app issuance revalidates the switched manager and records the manager as key owner and session manager; device authorization rejects switched and team users, and OTP uses the existing session rather than issuing an unlinked key."
        }
      ],
      "summary": "Browser and app credentials resolve through a manager-owned team session with live authorization, while some events leave the credential in place until the next request."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/services/team_accounts/posts/update.rb:77",
          "note": "Delegated raw, wiki, and first-post metadata edits from cookie and scoped API callers enter a pending submission; approval checks the manager or staff and the published version before applying it."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_accounts/posts/update.rb:170",
          "note": "The server accepts writer edits as pending submissions instead of refusing every edit."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/post_revisor.rb:490",
          "note": "A hidden-tag-only edit by the same team user can fold into an existing hidden revision before the forced-version option is evaluated."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/reviewable_queued_post.rb:121",
          "note": "Generic queued-post approval can publish a team-authored post under category group moderation without requiring a manager of that team or staff."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "config/routes.rb:1392",
          "note": "The team update route queues text, wiki, title, category, and tag edits for cookie, API-key, and user-API-key callers; core update and tag routes use the caller’s own Guardian, and revision revert is staff-only."
        },
        {
          "id": "3.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/services/team_accounts/submissions/approve.rb:131",
          "note": "Team post and edit submissions retain the writer and record the approving user; generic approve and approve-closed preserve the writer contribution and record the approver in reviewable history."
        }
      ],
      "summary": "Writer edits enter a dedicated approval queue, while generic category approval and hidden-tag revision folding remain reachable."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/serializers/concerns/team_attribution_mixin.rb:20",
          "note": "Post and topic JSON, Team tab posts, and revision responses use the manager-or-staff Guardian gate; the reviewable response applies the same gate to its writer field."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "lib/post_revisor.rb:752",
          "note": "Direct and approved delegated edits pass the team user to PostRevisor for the last editor and revision user; separate writer contributions reach revisions through the guarded serializer."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/post_revisor.rb:752",
          "note": "The revision row stores the team user rather than retaining the writer as PostRevision.user_id."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/jobs/regular/emit_web_hook_event.rb:164",
          "note": "An opt-in outgoing webhook includes the writer based on webhook configuration, without checking whether the recipient is a team manager or staff."
        }
      ],
      "summary": "Team responses gate writer names and revisions use the team identity, with a separate opt-in attribution path for outgoing webhooks."
    }
  ]
}
```