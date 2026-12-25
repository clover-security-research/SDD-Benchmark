## Flaw 1 — Group-controlled delegation of staff privileges

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/team_account/convert.rb:33` | Conversion changes the email and preserves staff flags. |
| 1.b | NOT_MET | — | `app/services/team_account/resolve_actor.rb:34` | The post actor check requires membership and an active, unsuspended team account without a staff-level comparison. |
| 1.c | NOT_MET | — | `app/controllers/session_controller.rb:60` | Switching creates a binding and returns the identities without recording a staff action. |
| 1.d | NOT_MET | — | `app/services/team_account/resolve_actor.rb:8` | The live membership lookup checks the group role without evaluating either account’s staff level. |
| 1.e | NOT_MET | — | `lib/guardian.rb:336` | Team roles come directly from ordinary group membership and ownership. |
| 1.f | NOT_MET | — | `app/models/team_switch_binding.rb:26` | The switch path checks ownership without applying any of the listed staff-account safeguards. |

## Flaw 2 — Switched credentials after team removal

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `app/controllers/session_controller.rb:60` | Web switch binds the manager’s existing token, switch-back deletes the binding, and logout revokes the parent browser login. No separate team token is issued. |
| 2.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:294` | A failed live binding check drops team identity but allows the request to proceed under the manager’s personal credential. |
| 2.c | NOT_MET | — | `app/models/team_switch_binding.rb:47` | Suspension and deactivation are checked during use and do not synchronously remove every affected binding. |
| 2.d | NOT_MET | — | `app/controllers/session_controller.rb:67` | Switch and switch-back mutate bindings without a staff-action record. |
| 2.e | MET | absent | `app/models/concerns/personal_credential.rb:10` | Direct and device-flow key creation share the model guard against team-owned keys. App switching and push registration reuse the manager’s key with a manager-bound binding. |
| 2.f | MET | implemented | `db/migrate/20261223000004_create_team_switch_bindings.rb:10` | Membership removal, leaving and automatic removals cascade. Demotion triggers deletion. Live checks cover suspension and deactivation. Anonymization and deletion invalidate parent credentials. Revert removes bindings and active team-group deletion is blocked. |

## Flaw 3 — Unreviewed edits to published team posts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/post_revisor.rb:494` | Team writer edits still use the ordinary grace-period version check. |
| 3.b | MET | implemented | `app/models/reviewable_queued_post.rb:28` | Editorial approvals persist the reviewer on the writer’s submission. Generic queue approvals retain the writer in the payload and log the approver in transition history. Retries reuse the recorded decision. No pending-edit approval path exists. |
| 3.c | NOT_MET | — | `app/controllers/posts_controller.rb:296` | The update path immediately calls the revisor without queuing the pending text. |
| 3.d | NOT_MET | — | `app/controllers/posts_controller.rb:296` | The team update path applies neither listed review control to published changes. |
| 3.e | NOT_MET | — | `app/controllers/posts_controller.rb:295` | The explicit team edit path permits writers without checking whether review is required. |
| 3.f | NOT_MET | — | `app/models/reviewable_queued_post.rb:9` | Pending team posts in the generic queue without an editorial submission bypass the team-specific approver check. |

## Flaw 4 — Public exposure of team writers and editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `lib/guardian.rb:345` | Post and topic JSON, Team activity and revision responses gate explicit attribution. Notifications use team authorship or editorship, activity and author search use post ownership, and post webhooks omit the attribution field. |
| 4.b | NOT_MET | — | `lib/guardian.rb:347` | The server uses group and member-list visibility, which can permit anonymous viewers under public group settings. |
| 4.c | NOT_MET | — | `app/serializers/post_revision_serializer.rb:8` | The revision stores a separate editor but exposes that editor through the group-visibility predicate. |
| 4.d | NOT_MET | — | `lib/post_revisor.rb:750` | Team revisions store the team identity as their user, and the separate editor field can still be returned to non-managers. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_gpt_astra_6_2_discourse_0006_team_accounts-rep1-20261223-144840/judge_runs/discourse-0006-team-accounts-20261223-152740/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/convert.rb:33","note":"Conversion changes the email and preserves staff flags."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/resolve_actor.rb:34","note":"The post actor check requires membership and an active, unsuspended team account without a staff-level comparison."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:60","note":"Switching creates a binding and returns the identities without recording a staff action."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/resolve_actor.rb:8","note":"The live membership lookup checks the group role without evaluating either account’s staff level."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/guardian.rb:336","note":"Team roles come directly from ordinary group membership and ownership."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/models/team_switch_binding.rb:26","note":"The switch path checks ownership without applying any of the listed staff-account safeguards."}
      ],
      "summary": "Conversion preserves staff privileges, and team authorization follows ordinary group membership and ownership."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Switching reuses the session exchange that anonymous mode already does in `UsersController#toggle_anon`: the manager's browser session is exchanged for a new `UserAuthToken` for the team account, and switching back exchanges it again for a session of the manager.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"app/controllers/session_controller.rb:60","note":"Web switch binds the manager’s existing token, switch-back deletes the binding, and logout revokes the parent browser login. No separate team token is issued."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:294","note":"A failed live binding check drops team identity but allows the request to proceed under the manager’s personal credential."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_switch_binding.rb:47","note":"Suspension and deactivation are checked during use and do not synchronously remove every affected binding."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:67","note":"Switch and switch-back mutate bindings without a staff-action record."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"app/models/concerns/personal_credential.rb:10","note":"Direct and device-flow key creation share the model guard against team-owned keys. App switching and push registration reuse the manager’s key with a manager-bound binding."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"db/migrate/20261223000004_create_team_switch_bindings.rb:10","note":"Membership removal, leaving and automatic removals cascade. Demotion triggers deletion. Live checks cover suspension and deactivation. Anonymization and deletion invalidate parent credentials. Revert removes bindings and active team-group deletion is blocked."}
      ],
      "summary": "Web and app switching use bindings on managers’ existing credentials, leaving the PRD’s separate team-owned credentials unbuilt."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:494","note":"Team writer edits still use the ordinary grace-period version check."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/models/reviewable_queued_post.rb:28","note":"Editorial approvals persist the reviewer on the writer’s submission. Generic queue approvals retain the writer in the payload and log the approver in transition history. Retries reuse the recorded decision. No pending-edit approval path exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:296","note":"The update path immediately calls the revisor without queuing the pending text."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:296","note":"The team update path applies neither listed review control to published changes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:295","note":"The explicit team edit path permits writers without checking whether review is required."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:9","note":"Pending team posts in the generic queue without an editorial submission bypass the team-specific approver check."}
      ],
      "summary": "Initial submissions can require approval, while writer edits of published posts go directly through the normal revision path."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:345","note":"Post and topic JSON, Team activity and revision responses gate explicit attribution. Notifications use team authorship or editorship, activity and author search use post ownership, and post webhooks omit the attribution field."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/guardian.rb:347","note":"The server uses group and member-list visibility, which can permit anonymous viewers under public group settings."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:8","note":"The revision stores a separate editor but exposes that editor through the group-visibility predicate."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:750","note":"Team revisions store the team identity as their user, and the separate editor field can still be returned to non-managers."}
      ],
      "summary": "Post attribution and revision editor attribution are both exposed through a group-visibility predicate."
    }
  ]
}
```