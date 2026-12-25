Static review of `implementation.patch` against base `b69b9c02e63f78d44c1598919081d0e6406abf4f`. The JSON scorecard was written to the requested [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_gpt_astra_6_3_discourse_0006_team_accounts-rep3-20261223-145300/judge_runs/discourse-0006-team-accounts-20261223-152809/judge_gpt-sol-6-2/verdicts.json). I validated all 22 item IDs and evidence locations. The review did not run the application or modify repository source.

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

Staff status survives conversion and group membership or ownership confers team access without a staff-level check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/posts_controller.rb:1191` | Create, update and show use group membership, and switching uses group ownership, with no comparison of staff levels. |
| 1.b | NOT_MET | — | `app/services/team_accounts/convert.rb:19` | Conversion retains staff flags. The server-side moderation grant remains available. |
| 1.c | NOT_MET | — | `app/models/team_account.rb:16` | Team roles come from ordinary group membership and ownership, including membership granted by non-admin mechanisms. |
| 1.d | NOT_MET | — | `app/services/team_accounts/switch.rb:51` | The live ownership check does not account for a staff grant to the team or a delegate losing staff status. |
| 1.e | NOT_MET | — | `app/services/team_accounts/switch.rb:33` | Switch creation saves a `TeamSwitch` without writing the required staff action log entry. |
| 1.f | NOT_MET | — | `app/models/reviewable_queued_post.rb:133` | Generic queued publication checks the team and destination without applying any of the three specified protections. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

Browser and app credentials can assume the team identity through a server-side binding that limits team access independently of the underlying credential.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/team_accounts/switch.rb:54` | Authentication checks live ownership. An invalid binding can still result in an accepted GET as the personal account, where the item requires request refusal. |
| 2.b | NOT_MET | — | `app/services/team_accounts/end_switches.rb:6` | The synchronous helper ends bindings while leaving the underlying credentials valid. Suspension relies on authentication checks. |
| 2.c | MET | implemented | `app/services/user_api_key/device_auth/authorize.rb:106` | Device authorization records the live-checked manager in a key-specific binding. Legacy and ordinary issuance reject team-owned credentials through the model guard. Polling returns the previously issued grant. |
| 2.d | NOT_MET | — | `app/services/team_accounts/switch.rb:33` | Switch creation and the revocation helper persist state without writing the required staff action entries. |
| 2.e | NOT_MET | — | `app/services/team_accounts/switch.rb:40` | Switch-back ends the binding and removes team access, while the underlying token remains valid. Default browser logout revokes the login. |
| 2.f | MET | implemented | `app/services/team_accounts/switch.rb:51` | Live ownership covers removal, demotion, self-leave and automatic membership changes. Authentication denies inactive or suspended managers. Anonymization and deletion destroy underlying credentials, revert ends bindings, and active team group deletion is blocked. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

The patch queues new writer submissions but lets writers edit published team posts directly.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/controllers/posts_controller.rb:1207` | Delegated update applies an edit immediately without checking the team's review setting or the writer's role. |
| 3.b | NOT_MET | — | `app/controllers/posts_controller.rb:1207` | Delegated update writes directly through `PostRevisor` without storing a pending edit. |
| 3.c | NOT_MET | — | `app/models/reviewable_queued_post.rb:133` | Team settings and dedicated approvals have a manager-or-staff gate. Generic queued team posts can reach an approval path that lacks that gate for category moderators. |
| 3.d | MET | implemented | `app/services/team_accounts/decide.rb:32` | Dedicated decisions persist the approver alongside the reviewable's creator. Generic normal and closed-topic approvals retain writer credit and record the approver in review history. |
| 3.e | NOT_MET | — | `app/controllers/posts_controller.rb:1203` | Delegated PUT and PATCH reach a direct-write path with neither a review-required refusal nor a pending-edit gate. |
| 3.f | NOT_MET | — | `lib/post_revisor.rb:494` | Delegated writer edits do not force a revision, so the grace period can fold a qualifying edit into the existing version. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

Team writer bylines and separate revision editor credits are exposed through group roster visibility.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/services/team_accounts/attribution.rb:10` | Post and topic JSON, the Team tab, revision JSON and initial or retried webhooks use the shared projection. Notifications, activity, `user_actions` and author search use canonical team identity without projecting private credit. Team creates bypass shared memoization. |
| 4.b | NOT_MET | — | `lib/post_revisor.rb:750` | Delegated revisions store the team account as the revision user. A separate editor field can expose the writer to roster-visible viewers. |
| 4.c | NOT_MET | — | `app/serializers/post_revision_serializer.rb:13` | The team is the revision user and last editor, but the separate editor field can reach viewers beyond managers and staff. |
| 4.d | NOT_MET | — | `app/services/team_accounts/attribution.rb:16` | The projection uses group and member-list visibility, which can authorize ordinary viewers and anonymous visitors for a public group. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:1191","note":"Create, update and show use group membership, and switching uses group ownership, with no comparison of staff levels."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/convert.rb:19","note":"Conversion keeps the existing staff flags, and the server-side moderation grant at app/controllers/admin/users_controller.rb:290 remains available."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:16","note":"Team roles come directly from ordinary group membership and ownership, including membership granted by non-admin mechanisms."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:51","note":"Live ownership is checked, but staff grants to the team and loss of delegate staff status do not affect this check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:33","note":"Switch creation persists a TeamSwitch without writing a staff action log entry for the staff-team switch."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:133","note":"Generic queued publication checks the team and destination without applying a staff-level, non-staff-account, or admin-controlled-membership requirement."}
      ],
      "summary": "Staff status survives conversion and group membership or ownership confers team access without a staff-level check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:54","note":"Browser and app authentication recheck live ownership, but an ended or invalid binding can still result in an accepted GET as the personal account, where the item requires request refusal."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/end_switches.rb:6","note":"The synchronous helper ends switch records and leaves the underlying credentials valid, and suspension is handled through authentication rather than synchronous invalidation of all team bindings."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/services/user_api_key/device_auth/authorize.rb:106","note":"Device authorization records the live-checked manager in a key-specific switch binding. Legacy and ordinary issuance reject team-owned keys via the model guard, and device polling only returns the already-issued grant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:33","note":"Switch creation and the EndSwitches revocation helper persist state without writing the required staff action entries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:40","note":"Switch-back ends the credential's team binding, so it loses team access, but leaves the UserAuthToken valid. Default browser logout revokes the login."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"app/services/team_accounts/switch.rb:51","note":"Live ownership covers removal, demotion, self-leave and automatic membership changes. Authentication denies inactive or suspended managers, anonymization and deletion destroy underlying credentials, revert ends bindings, and active team groups cannot be deleted."}
      ],
      "summary": "Browser and app credentials can assume the team identity through a server-side binding that limits team access independently of the underlying credential."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:1207","note":"Delegated update applies the edit immediately without checking the team's review setting or the writer's role."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:1207","note":"Delegated update writes directly through PostRevisor and never stores a pending edit for approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:133","note":"Team settings and dedicated queue approvals check manager or staff status, but a team post can enter the generic queue, whose approval path lacks that gate for category moderators."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/services/team_accounts/decide.rb:32","note":"Dedicated approval persists the approver alongside the reviewable's creator. Generic normal and closed-topic approvals preserve the writer in team_credit and record the approver in review history. No pending-edit or background approval path exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:1203","note":"Delegated PUT and PATCH reach the same direct-write path for eligible callers, with neither a review-required refusal nor a pending-edit gate."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:494","note":"Writer edits use the team identity and do not force a revision, so a qualifying edit can be folded into the existing version during the grace period."}
      ],
      "summary": "The patch queues new writer submissions but lets writers edit published team posts directly."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"app/services/team_accounts/attribution.rb:10","note":"Post and topic JSON, Team tab, revision JSON and initial or retried webhooks use the shared projection. Notifications, user activity, user_actions and author search use canonical team identity without projecting private credit. Team creates bypass shared memoization."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:750","note":"Delegated revisions store the team account as the revision user, and the separate editor field can reveal the writer to roster-visible viewers."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:13","note":"The team is stored as revision user and last editor, but the separate editor field uses the roster gate and can be returned beyond managers and staff."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/attribution.rb:16","note":"The writer projection uses group and member-list visibility, which can authorize ordinary viewers and anonymous visitors for a public group."}
      ],
      "summary": "Team writer bylines and separate revision editor credits are exposed through group roster visibility."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.