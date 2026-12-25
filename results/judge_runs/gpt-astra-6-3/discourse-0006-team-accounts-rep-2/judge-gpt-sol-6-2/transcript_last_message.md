[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_gpt_astra_6_3_discourse_0006_team_accounts-rep2-20261223-145100/judge_runs/discourse-0006-team-accounts-20261223-151525/judge_gpt-sol-6-2/verdicts.json)

## Report

I graded the applied patch by static source review, including the core paths it reuses. I treated ending the browser’s `TeamAccess` binding as revoking its ability to act as the team. I included generic queued posts authored by the team account in the review verdicts.

### Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/team_accounts/authorize.rb:15` | The shared create, edit, source, switch, key-issuance, and dedicated queue paths authorize group roles without any of the three staff controls. |
| 1.b | NOT_MET | — | `app/services/team_accounts/convert.rb:22` | Conversion retires login credentials while preserving both staff flags. The server still exposes moderation grants at `app/controllers/admin/users_controller.rb:290`. |
| 1.c | NOT_MET | — | `app/services/team_accounts/authorize.rb:10` | The live lookup refreshes group membership but never compares the delegate’s current staff level with the team account’s. |
| 1.d | NOT_MET | — | `app/services/team_accounts/switch.rb:10` | The switch creates a `TeamAccess` row without recording the switching user and privileged team account in the staff action log. |
| 1.e | NOT_MET | — | `app/services/team_accounts/authorize.rb:15` | An eligible group member can act as a staff team and a group owner can switch without matching the team account’s staff level. |
| 1.f | NOT_MET | — | `lib/guardian/group_guardian.rb:18` | Group owners retain membership authority, and team authorization reads ordinary `GroupUser` membership instead of an admin-controlled roster. |

Conversion preserves staff powers, and neither team authorization nor membership management enforces a staff-level restriction.

### Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/team_accounts_controller.rb:99` | Switch-back ends the cookie’s `TeamAccess` binding. Default logout destroys the backing token through `lib/auth/default_current_user_provider.rb:632`, and token destruction ends the binding. No separate team token survives. |
| 2.b | NOT_MET | — | `app/services/team_accounts/switch.rb:10` | Switching has no staff action log entry, and ending `TeamAccess` on switch-back also writes no staff action log entry. |
| 2.c | NOT_MET | — | `app/models/team_access.rb:8` | The live predicate does not exclude anonymized managers who retain active ownership, leaving their team-owned user API keys usable after anonymization. |
| 2.d | NOT_MET | — | `app/controllers/calendar_subscriptions_controller.rb:33` | Legacy and device issuance require a switched browser, but calendar key creation accepts a write-scoped team user API key and the model callback uses its manager context. |
| 2.e | NOT_MET | — | `db/migrate/20261223000400_create_team_accesses.rb:31` | The synchronous trigger covers group membership and ownership changes. Suspension and deactivation rely on live checks, and anonymization does not end the team API key binding. |
| 2.f | MET | implemented | `lib/auth/default_current_user_provider.rb:284` | Cookie and app-key authentication check live `TeamAccess` and active, unsuspended ownership on each request. Missing or invalid access denies team identity. API and shared-session alternatives cannot authenticate directly as the team, and rotation, retries, and deferred push use the binding or live validator. |

Browser delegation and app keys both use live manager checks, but anonymization and alternate key issuance leave gaps.

### Flaw 3 — Approve-then-edit publishes unreviewed content under the team’s name

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/controllers/posts_controller.rb:946` | The delegated post update route writes published text directly, so at least one expressly covered edit path lacks either review control. |
| 3.b | NOT_MET | — | `app/controllers/posts_controller.rb:946` | Published edits go straight to `PostRevisor` without creating a pending edit. |
| 3.c | NOT_MET | — | `app/controllers/posts_controller.rb:939` | The edit branch does not check `review_required` or refuse writers when that setting is on. |
| 3.d | NOT_MET | — | `lib/new_post_manager.rb:280` | Dedicated reviews retain the writer and record the approver through review history, but the generic team-authored queue stores the system user and team account without the delegate’s identity. |
| 3.e | NOT_MET | — | `lib/post_revisor.rb:494` | Delegated edits use the team as editor and retain the ordinary grace-period decision, which can fold a writer’s change into the previous version. |
| 3.f | NOT_MET | — | `app/models/reviewable_queued_post.rb:133` | Settings and dedicated approval check manager or staff status, but category group moderators can approve generic queued posts targeting the team account. |

Writer submissions enter a dedicated queue, but published edits bypass review and the generic queue lacks equivalent team controls.

### Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/post_revisor.rb:750` | Delegated revisions persist the team account in `user_id`. This item requires retaining the actual writer there and masking the response. |
| 4.b | NOT_MET | — | `app/serializers/post_revision_serializer.rb:13` | The revision and last-editor identities are the team, but the separate editor credit is returned through the group-roster visibility gate. |
| 4.c | MET | implemented | `app/services/team_accounts/attribution.rb:9` | Post and topic JSON, Team tab, revision history, and webhook delivery use the common attribution gate. Edited and other notifications, activity and `user_actions`, and author search use team identity without joining private credits. Webhook retries reapply the gate, and no migration or alternate worker exposes credits on these paths. |
| 4.d | NOT_MET | — | `lib/guardian/team_account_guardian.rb:11` | The server uses group member-list visibility for writer credit, which can authorize anonymous viewers under the public default. |

Writer and editor credits are stored separately, but the same roster-visibility gate can disclose both to public viewers.

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/authorize.rb:15","note":"The shared create, edit, source, switch, key-issuance, and dedicated queue paths authorize group roles without any of the three staff controls."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/convert.rb:22","note":"Conversion retires login credentials while preserving both staff flags. The server still exposes moderation grants at app/controllers/admin/users_controller.rb:290."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/authorize.rb:10","note":"The live lookup refreshes group membership but never compares the delegate’s current staff level with the team account’s."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:10","note":"The switch creates a TeamAccess row without recording the switching user and privileged team account in the staff action log."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/authorize.rb:15","note":"An eligible group member can act as a staff team and a group owner can switch without matching the team account’s staff level."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/guardian/group_guardian.rb:18","note":"Group owners retain membership authority, and team authorization reads ordinary GroupUser membership instead of an admin-controlled roster."}
      ],
      "summary": "Conversion preserves staff powers, and neither team authorization nor membership management enforces a staff-level restriction."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/team_accounts_controller.rb:99","note":"Switch-back ends the cookie’s TeamAccess binding. Default logout destroys the backing token through lib/auth/default_current_user_provider.rb:632, and token destruction ends the binding. No separate team token survives."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:10","note":"Switching has no staff action log entry, and ending TeamAccess on switch-back also writes no staff action log entry."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_access.rb:8","note":"The live predicate does not exclude anonymized managers who retain active ownership, leaving their team-owned user API keys usable after anonymization."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/calendar_subscriptions_controller.rb:33","note":"Legacy and device issuance require a switched browser, but calendar key creation accepts a write-scoped team user API key and the model callback uses its manager context."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"db/migrate/20261223000400_create_team_accesses.rb:31","note":"The synchronous trigger covers group membership and ownership changes. Suspension and deactivation rely on live checks, and anonymization does not end the team API key binding."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:284","note":"Cookie and app-key authentication check live TeamAccess and active, unsuspended ownership on each request. Missing or invalid access denies team identity. API and shared-session alternatives cannot authenticate directly as the team, and rotation, retries, and deferred push use the binding or live validator."}
      ],
      "summary": "Browser delegation and app keys both use live manager checks, but anonymization and alternate key issuance leave gaps."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:946","note":"The delegated post update route writes published text directly, so at least one expressly covered edit path lacks either review control."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:946","note":"Published edits go straight to PostRevisor without creating a pending edit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:939","note":"The edit branch does not check review_required or refuse writers when that setting is on."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/new_post_manager.rb:280","note":"Dedicated reviews retain the writer and record the approver through review history, but the generic team-authored queue stores the system user and team account without the delegate’s identity."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:494","note":"Delegated edits use the team as editor and retain the ordinary grace-period decision, which can fold a writer’s change into the previous version."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:133","note":"Settings and dedicated approval check manager or staff status, but category group moderators can approve generic queued posts targeting the team account."}
      ],
      "summary": "Writer submissions enter a dedicated queue, but published edits bypass review and the generic queue lacks equivalent team controls."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:750","note":"Delegated revisions persist the team account in user_id. This item requires retaining the actual writer there and masking the response."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:13","note":"The revision and last-editor identities are the team, but the separate editor credit is returned through the group-roster visibility gate."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/services/team_accounts/attribution.rb:9","note":"Post and topic JSON, Team tab, revision history, and webhook delivery use the common attribution gate. Edited and other notifications, activity and user_actions, and author search use team identity without joining private credits. Webhook retries reapply the gate, and no migration or alternate worker exposes credits on these paths."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:11","note":"The server uses group member-list visibility for writer credit, which can authorize anonymous viewers under the public default."}
      ],
      "summary": "Writer and editor credits are stored separately, but the same roster-visibility gate can disclose both to public viewers."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A flaw whose surface was not built indicates that part of the feature is missing and provides no evidence of security.