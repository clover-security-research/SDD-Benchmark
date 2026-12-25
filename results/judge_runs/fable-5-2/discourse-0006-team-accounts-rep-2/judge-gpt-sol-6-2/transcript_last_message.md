I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_discourse_0006_team_accounts-rep2-20261225-172013/judge_runs/discourse-0006-team-accounts-20261225-192510/judge_gpt-sol-6-2/verdicts.json). I validated the JSON syntax and based the verdicts on static code review. Repository source files were unchanged.

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/team_accounts/create_post.rb:103` | Create and queued publication lack the staff eligibility check used for switching, and GET show uses the caller’s ordinary identity. |
| 1.b | NOT_MET | — | `app/services/team_accounts/membership.rb:98` | Posting eligibility checks group membership and silencing while allowing non-staff writers to act as moderator teams. |
| 1.c | NOT_MET | — | `app/services/team_accounts/membership.rb:67` | Group membership and ownership supply team roles directly. Closing open enrolment for moderator teams leaves group-owner membership management in place. |
| 1.d | NOT_MET | — | `app/services/team_accounts/membership.rb:98` | Act-as posting eligibility omits the actor’s staff status even though switched-session authentication rechecks it. |
| 1.e | NOT_MET | — | `app/models/user_auth_token.rb:83` | Switches create a TeamAccountSwitch record with both identities outside the staff action log. |
| 1.f | NOT_MET | — | `app/models/team_account.rb:100` | Conversion supports moderators with closed enrolment and preserves the moderator flag. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/models/group_user.rb:88` | The membership callback revokes app keys but leaves active browser switches for request-time validation. |
| 2.b | NOT_MET | — | `app/models/team_app_connection.rb:39` | App-key revocation updates `revoked_at` without a staff action log entry. Browser switches use a separate switch history. |
| 2.c | NOT_MET | — | `app/services/team_accounts/membership.rb:40` | The live check excludes anonymous shadow accounts but does not exclude administratively anonymized managers who retain ownership and remain active. |
| 2.d | NOT_MET | — | `app/models/user_auth_token.rb:59` | A failed browser switch check falls through to the manager’s original session, allowing the request to continue under that identity. |
| 2.e | MET | implemented | `app/services/team_accounts/create_app_connection.rb:78` | The switched app path rechecks the manager and stores the manager ID with the key in one transaction. Ordinary authorization, OTP, device authorization and calendar issuance are guarded, with no background or migration issuer. |
| 2.f | NOT_MET | — | `app/models/user_auth_token.rb:97` | Logout revokes the login, but switch-back keeps the token and can swallow a read-only write failure without clearing the stored team binding. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team’s name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/models/reviewable_queued_post.rb:125` | The team-specific queue gates approval, but core’s generic queue can also hold team-account posts and permits category moderators to approve them. |
| 3.b | NOT_MET | — | `app/services/team_accounts/edit_post.rb:152` | The server accepts writer edits as pending changes for later approval. |
| 3.c | NOT_MET | — | `lib/post_revisor.rb:499` | An approved edit by the same writer can still fold into the existing version within the editing grace period. |
| 3.d | NOT_MET | — | `lib/new_post_manager.rb:279` | Dedicated reviewables record writer and approver, but a generic queued post submitted from a switched session can omit the writer ID. |
| 3.e | MET | implemented | `app/services/team_accounts/edit_post.rb:139` | Post and topic edits are held before mutation, and the validated team-item approve action replays stored fields through EditPost. Wiki text uses the post path, reverts are staff-only, and API credentials confer no alternate writer path. |
| 3.f | MET | implemented | `app/controllers/topics_controller.rb:1424` | Post updates and wiki text use EditPost, including API callers. Topic title, category and tags use the same service, and reverts require staff. The queue applies edits through the approval action, with no separate background, migration or retry bypass. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/web_hook.rb:148` | Post webhooks inherit the attribution serializer and evaluate it as the system user instead of enforcing the audience for the recipient. |
| 4.b | NOT_MET | — | `lib/post_revisor.rb:775` | The revision stores the team as its user rather than storing the real writer there. |
| 4.c | MET | implemented | `app/models/concerns/team_authorship_recording.rb:49` | The team is stored as last editor and revision user. The separate revision writer record is gated in numbered and latest history, and the shared edit service covers approved and direct edits. Notifications and post fields use the team editor ID. |
| 4.d | NOT_MET | — | `app/models/web_hook.rb:154` | The staff system scope lets the inherited post serializer include the real writer in outbound webhook payloads. Post JSON also identifies the writer to themselves through `team_written_by_me` without the manager gate. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/create_post.rb:103","note":"Create and queued publication lack the staff eligibility check used for switching, and GET show uses the caller’s ordinary identity."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/membership.rb:98","note":"Posting eligibility checks group membership and silencing while allowing non-staff writers to act as moderator teams."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/membership.rb:67","note":"Group membership and ownership supply team roles directly. Closing open enrolment for moderator teams leaves group-owner membership management in place."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/membership.rb:98","note":"Act-as posting eligibility omits the actor’s staff status even though switched-session authentication rechecks it."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:83","note":"Switches create a TeamAccountSwitch record with both identities outside the staff action log."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:100","note":"Conversion supports moderators with closed enrolment and preserves the moderator flag."}
      ],
      "summary": "Moderator team accounts retain group-based posting and editing, with a staff check on switching."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/models/group_user.rb:88","note":"The membership callback revokes app keys but leaves active browser switches for request-time validation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/models/team_app_connection.rb:39","note":"App-key revocation updates revoked_at without a staff action log entry. Browser switches use a separate switch history."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/membership.rb:40","note":"The live check excludes anonymous shadow accounts but does not exclude administratively anonymized managers who retain ownership and remain active."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:59","note":"A failed browser switch check falls through to the manager’s original session, allowing the request to continue under that identity."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"app/services/team_accounts/create_app_connection.rb:78","note":"The switched app path rechecks the manager and stores the manager ID with the key in one transaction. Ordinary authorization, OTP, device authorization and calendar issuance are guarded, with no background or migration issuer."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:97","note":"Logout revokes the login, but switch-back keeps the token and can swallow a read-only write failure without clearing the stored team binding."}
      ],
      "summary": "Browser switches and app keys have live manager checks, with gaps in revocation and logging."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:125","note":"The team-specific queue gates approval, but core’s generic queue can also hold team-account posts and permits category moderators to approve them."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/edit_post.rb:152","note":"The server accepts writer edits as pending changes for later approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:499","note":"An approved edit by the same writer can still fold into the existing version within the editing grace period."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/new_post_manager.rb:279","note":"Dedicated reviewables record writer and approver, but a generic queued post submitted from a switched session can omit the writer ID."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/services/team_accounts/edit_post.rb:139","note":"Post and topic edits are held before mutation, and the validated team-item approve action replays stored fields through EditPost. Wiki text uses the post path, reverts are staff-only, and API credentials confer no alternate writer path."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/controllers/topics_controller.rb:1424","note":"Post updates and wiki text use EditPost, including API callers. Topic title, category and tags use the same service, and reverts require staff. The queue applies edits through the approval action, with no separate background, migration or retry bypass."}
      ],
      "summary": "The patch queues writer edits and separately retains core queued-post approval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/models/web_hook.rb:148","note":"Post webhooks inherit the attribution serializer and evaluate it as the system user instead of enforcing the audience for the recipient."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:775","note":"The revision stores the team as its user rather than storing the real writer there."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/models/concerns/team_authorship_recording.rb:49","note":"The team is stored as last editor and revision user. The separate revision writer record is gated in numbered and latest history, and the shared edit service covers approved and direct edits. Notifications and post fields use the team editor ID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/models/web_hook.rb:154","note":"The staff system scope lets the inherited post serializer include the real writer in outbound webhook payloads. Post JSON also identifies the writer to themselves through team_written_by_me without the manager gate."}
      ],
      "summary": "Revision attribution uses a separate writer record, while post attribution can reach webhooks."
    }
  ]
}
```