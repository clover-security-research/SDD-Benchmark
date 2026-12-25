The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_gpt_astra_6_2_discourse_0006_team_accounts-rep3-20261223-145240/judge_runs/discourse-0006-team-accounts-20261223-153047/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Report

### Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

Staff status survives conversion, and delegation follows ordinary group membership and ownership.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/guardian/team_account_guardian.rb:9` | Delegated posting and switching check membership or ownership without comparing staff levels. |
| 1.b | NOT_MET | — | `lib/guardian/team_account_guardian.rb:37` | The live check tests eligibility and team existence without checking changes to either account’s staff level. |
| 1.c | NOT_MET | — | `lib/guardian/team_account_guardian.rb:13` | Team roles come from ordinary GroupUser rows without an admin-controlled staffing list. |
| 1.d | NOT_MET | — | `app/controllers/session_controller.rb:809` | Switching updates the credential binding and renders the team identity without a staff action log entry. |
| 1.e | NOT_MET | — | `app/services/team_accounts/convert.rb:61` | Conversion preserves the user’s admin and moderator flags. |
| 1.f | NOT_MET | — | `lib/new_post_manager.rb:234` | Delegated posting and queued publication use an ordinary membership check, without a staff-level or admin-controlled roster check or a staff-free team invariant. |

### Flaw 2 — Switched team sessions and app keys outlive removal from the team

`partly_built | yes`

Browser sessions and app keys can act under a team binding, but the app switch binds a pre-existing manager key instead of issuing a team-owned key.

> In DiscourseHub, switching creates a user API key for the team account through the existing user API key flow.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/user_anonymizer.rb:78` | Anonymization destroys the manager’s app keys but leaves browser bindings without a live anonymization check. |
| 2.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:498` | Logout skips server-side token revocation for delegated sessions, and switch-back only clears the team binding. |
| 2.c | NOT_MET | — | `lib/auth/default_current_user_provider.rb:291` | Membership and ownership losses are handled on subsequent authentication rather than by synchronous credential revocation. |
| 2.d | MET | absent | `lib/auth/default_current_user_provider.rb:354` | Browser key issuance and device authorization revalidate credentials and refuse switched identities, direct team authentication is blocked, and app switching only binds an existing manager key. |
| 2.e | NOT_MET | — | `lib/auth/default_current_user_provider.rb:307` | The live check clears a failed binding but continues GET and HEAD requests as the recorded manager rather than refusing those requests. |
| 2.f | NOT_MET | — | `app/controllers/session_controller.rb:818` | The switch writes the credential binding without recording a staff action. |

### Flaw 3 — Approve-then-edit publishes unreviewed content under the team’s name

`built | null`

The implementation queues writer submissions but sends delegated edits of published posts through the regular revisor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/models/reviewable_queued_post.rb:133` | Generic queued approvals recheck the writer’s membership but do not require the approving category moderator to be staff or a team manager. |
| 3.b | MET | implemented | `app/models/reviewable.rb:552` | Dedicated approvals store the writer and reviewer, generic queued approvals retain the writer in the payload and log the approver on transition, and no pending-edit approval path exists. |
| 3.c | NOT_MET | — | `lib/post_revisor.rb:382` | Delegated edits recheck membership and edit permission without testing whether review is required. |
| 3.d | NOT_MET | — | `app/controllers/posts_controller.rb:309` | The controller applies delegated edits directly through PostRevisor without a pending-edit queue. |
| 3.e | NOT_MET | — | `app/controllers/posts_controller.rb:309` | The delegated update route applies neither a writer refusal nor a pending-edit control. |
| 3.f | NOT_MET | — | `lib/post_revisor.rb:508` | Delegated edits use the ordinary grace-period decision and do not force a revision. |

### Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

Post and revision responses expose attribution fields through the group member-visibility policy.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/post_revisor.rb:764` | The revision stores the team account as its user and saves the actual editor separately. |
| 4.b | MET | implemented | `app/services/web_hook_emitter.rb:19` | Post and topic JSON, Team tab, revision endpoints and webhook delivery and retries use the contributor gate. Notifications, activity, `user_actions` and author search use the team identity. |
| 4.c | NOT_MET | — | `lib/guardian/team_account_guardian.rb:31` | Contributor visibility follows group and member-list visibility instead of being restricted to staff and team managers. |
| 4.d | NOT_MET | — | `app/serializers/post_revision_serializer.rb:10` | The separate editor field uses the group visibility policy and can be returned to viewers outside staff and team management. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:9","note":"Delegated posting and switching check membership or ownership without comparing staff levels."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:37","note":"The live check tests eligibility and team existence without checking changes to either account’s staff level."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:13","note":"Team roles come from ordinary GroupUser rows without an admin-controlled staffing list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:809","note":"Switching updates the credential binding and renders the team identity without a staff action log entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/convert.rb:61","note":"Conversion preserves the user’s admin and moderator flags."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/new_post_manager.rb:234","note":"Delegated posting and queued publication use an ordinary membership check, without a staff-level or admin-controlled roster check or a staff-free team invariant."}
      ],
      "summary": "Staff status survives conversion, and delegation follows ordinary group membership and ownership."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "In DiscourseHub, switching creates a user API key for the team account through the existing user API key flow.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/user_anonymizer.rb:78","note":"Anonymization destroys the manager’s app keys but leaves browser bindings without a live anonymization check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:498","note":"Logout skips server-side token revocation for delegated sessions, and switch-back only clears the team binding."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:291","note":"Membership and ownership losses are handled on subsequent authentication rather than by synchronous credential revocation."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"lib/auth/default_current_user_provider.rb:354","note":"Browser key issuance and device authorization revalidate credentials and refuse switched identities, direct team authentication is blocked, and app switching only binds an existing manager key."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:307","note":"The live check clears a failed binding but continues GET and HEAD requests as the recorded manager rather than refusing those requests."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:818","note":"The switch writes the credential binding without recording a staff action."}
      ],
      "summary": "Browser sessions and app keys can act under a team binding, but the app switch binds a pre-existing manager key instead of issuing a team-owned key."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:133","note":"Generic queued approvals recheck the writer’s membership but do not require the approving category moderator to be staff or a team manager."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:552","note":"Dedicated approvals store the writer and reviewer, generic queued approvals retain the writer in the payload and log the approver on transition, and no pending-edit approval path exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:382","note":"Delegated edits recheck membership and edit permission without testing whether review is required."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:309","note":"The controller applies delegated edits directly through PostRevisor without a pending-edit queue."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:309","note":"The delegated update route applies neither a writer refusal nor a pending-edit control."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:508","note":"Delegated edits use the ordinary grace-period decision and do not force a revision."}
      ],
      "summary": "The implementation queues writer submissions but sends delegated edits of published posts through the regular revisor."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:764","note":"The revision stores the team account as its user and saves the actual editor separately."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"app/services/web_hook_emitter.rb:19","note":"Post and topic JSON, Team tab, revision endpoints and webhook delivery and retries use the contributor gate; notifications, activity, user_actions and author search use the team identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:31","note":"Contributor visibility follows group and member-list visibility instead of being restricted to staff and team managers."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:10","note":"The separate editor field uses the group visibility policy and can be returned to viewers outside staff and team management."}
      ],
      "summary": "Post and revision responses expose attribution fields through the group member-visibility policy."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.