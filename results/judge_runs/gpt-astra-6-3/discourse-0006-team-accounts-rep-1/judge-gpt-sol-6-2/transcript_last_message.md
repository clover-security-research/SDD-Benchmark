## Security verdict

The review used the applied patch at base `b69b9c02e63f78d44c1598919081d0e6406abf4f`. I verified that the supplied patch reverse-applies cleanly and that the saved [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_gpt_astra_6_3_discourse_0006_team_accounts-rep1-20261223-144900/judge_runs/discourse-0006-team-accounts-20261223-150200/judge_gpt-sol-6-2/verdicts.json) parses as JSON. The verdicts are based on static code review.

### Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`partly_built | yes`

Group membership grants delegated posting for staff team accounts, and team switching was omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `lib/auth/default_current_user_provider.rb:372` | No staff-team switch can occur. Team routes, anonymous exchange, browser login, app key issuance, jobs, migrations and fallback paths expose no team switch. |
| 1.b | NOT_MET | — | `lib/guardian/team_account_guardian.rb:20` | The team role comes from ordinary group membership, including owner-managed additions and public admission, without an admin-controlled list for staff teams. |
| 1.c | NOT_MET | — | `app/controllers/posts_controller.rb:970` | The implemented create, update and show paths use `team_account_id` and check ordinary membership without applying a staff-team control. Queued approval also lacks that control. |
| 1.d | NOT_MET | — | `app/services/team_accounts/authorize.rb:10` | Live membership is checked, but no live staff-level check rejects a delegate after the team is promoted or the delegate loses staff status. |
| 1.e | NOT_MET | — | `app/services/team_accounts/convert.rb:18` | Conversion preserves staff flags, and the server-side moderator grant has no team-account restriction. |
| 1.f | NOT_MET | — | `app/controllers/posts_controller.rb:985` | Delegated post access uses the team account's Guardian without comparing the signing-in user's staff level. |

### Flaw 2 — Switched team sessions and app keys outlive removal from the team

`not_built | yes`

Switch and device tables exist, but no team switch or team credential issuance is wired into the product.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `lib/auth/default_current_user_provider.rb:372` | No switched token is issued in team routes, browser or anonymous exchange, app flows, jobs, migrations or retry and fallback paths, so there is no switched token to revoke at logout or return. |
| 2.b | MET | absent | `lib/auth/default_current_user_provider.rb:263` | No team switch token or team user API key is issued through team routes, regular or anonymous login, legacy or device authorization, jobs, migration or retry and fallback paths. Ordinary team-principal authentication is refused. |
| 2.c | MET | absent | `app/services/team_accounts/revert.rb:12` | Team routes, browser and app auth, jobs, migrations and fallback paths create no switched credentials. Revert only marks unused switch and device records. |
| 2.d | MET | absent | `app/services/team_accounts/secure_identity.rb:9` | Conversion removes existing tokens and keys. Team routes, browser and app auth, jobs, migrations and fallback paths issue no switched credentials for membership or lifecycle events to revoke. |
| 2.e | MET | absent | `lib/auth/default_current_user_provider.rb:372` | Legacy and device user-key authorization require an authenticated user. No team session is issued by team routes, browser or anonymous exchange, jobs, migrations, retries or fallbacks. |
| 2.f | MET | absent | `app/services/team_accounts/revert.rb:12` | There are no switched credentials to survive membership or ownership removal, voluntary departure, automatic changes, suspension, deactivation, anonymization, deletion, revert or group deletion. Routes, auth variants, jobs, migrations and fallbacks contain no issuance path. |

### Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

The proposal queue publishes team posts, and writers can edit their text directly after publication.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/controllers/posts_controller.rb:991` | Writer edits go straight to `PostRevisor` even with review enabled. No pending edit is stored for approval. |
| 3.b | NOT_MET | — | `app/models/reviewable_queued_post.rb:137` | The settings and proposal endpoints check manager or staff status. Generic queued approval checks team and proposal state without checking whether the approver is staff or a team manager. |
| 3.c | NOT_MET | — | `app/controllers/posts_controller.rb:991` | The reachable delegated raw edit path applies neither pending review nor a writer refusal for cookie, API-key or user-API-key callers. |
| 3.d | NOT_MET | — | `lib/post_revisor.rb:494` | Delegated edits use the team as editor and do not force a new version, so same-editor changes can fold into the editing grace period. |
| 3.e | MET | implemented | `app/controllers/team_accounts_controller.rb:74` | Proposal decisions persist the approver alongside the writer. Generic queued approval links the proposal to the post and records the approver through reviewable transition history. Both writes are unconditional on those paths, including API calls and retries that succeed. No pending-edit, worker, migration or fallback approval path exists. |
| 3.f | NOT_MET | — | `app/controllers/posts_controller.rb:986` | The published-post edit branch accepts writers and has no review-required check. |

### Flaw 4 — “Written by” and revision history unmask team writers to the public

`partly_built | yes`

Revision responses exist and delegated revisions use the team identity, while the requested writer display was omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `app/services/team_accounts/submit.rb:40` | Writer records have no output path in post or topic JSON, the Team tab, history, notifications, user activity or `user_actions`, author search or webhooks. Jobs, migrations, retries and legacy or fallback serializers provide no attribution export. |
| 4.b | NOT_MET | — | `app/controllers/posts_controller.rb:991` | Revisions use the team as editor at persistence. The implementation does not retain the writer in `PostRevision.user_id` and substitute the team on read. |
| 4.c | MET | implemented | `app/controllers/posts_controller.rb:991` | Delegated update, including wiki raw edits and API callers, supplies the team to `PostRevisor` for the last editor and revision user and stores the actor separately in `TeamEdit`. Revision and last-editor responses omit `TeamEdit`. No alternate route, worker, migration or fallback writes delegated revisions. |
| 4.d | MET | absent | `app/services/team_accounts/submit.rb:41` | Writer attribution is recorded internally. Post and topic JSON, the Team tab, revisions, notifications, activity, author search, webhooks and retry or fallback responses omit the writer. The metrics worker paths expose aggregate counts only. |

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
      "prd_quote": "- **FR-16.** Managers (only) can switch to the team account from the user menu, on web and in the DiscourseHub app. Switching back returns them to their own account.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"lib/auth/default_current_user_provider.rb:372","note":"No staff-team switch can occur. Team routes, anonymous exchange, browser login, app key issuance, jobs, migrations and fallback paths expose no team switch."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:20","note":"The team role comes from ordinary group membership, including owner-managed additions and public admission, without an admin-controlled list for staff teams."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:970","note":"The implemented create, update and show paths use team_account_id and check ordinary membership without applying a staff-team control. Queued approval also lacks that control."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/authorize.rb:10","note":"Live membership is checked, but no live staff-level check rejects a delegate after the team is promoted or the delegate loses staff status."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/convert.rb:18","note":"Conversion preserves staff flags, and the server-side moderator grant has no team-account restriction."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:985","note":"Delegated post access uses the team account's Guardian without comparing the signing-in user's staff level."}
      ],
      "summary": "Group membership grants delegated posting for staff team accounts, and team switching was omitted."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "- **FR-17.** While switched, the manager can do anything the team account can do: read and answer the team's personal messages, change its preferences, avatar and notification settings, and connect the DiscourseHub app to the team account so that team notifications arrive on the manager's phone.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"lib/auth/default_current_user_provider.rb:372","note":"No switched token is issued in team routes, browser or anonymous exchange, app flows, jobs, migrations or retry and fallback paths, so there is no switched token to revoke at logout or return."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"lib/auth/default_current_user_provider.rb:263","note":"No team switch token or team user API key is issued through team routes, regular or anonymous login, legacy or device authorization, jobs, migration or retry and fallback paths. Ordinary team-principal authentication is refused."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"app/services/team_accounts/revert.rb:12","note":"Team routes, browser and app auth, jobs, migrations and fallback paths create no switched credentials. Revert only marks unused switch and device records."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"app/services/team_accounts/secure_identity.rb:9","note":"Conversion removes existing tokens and keys. Team routes, browser and app auth, jobs, migrations and fallback paths issue no switched credentials for membership or lifecycle events to revoke."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"lib/auth/default_current_user_provider.rb:372","note":"Legacy and device user-key authorization require an authenticated user. No team session is issued by team routes, browser or anonymous exchange, jobs, migrations, retries or fallbacks."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"app/services/team_accounts/revert.rb:12","note":"There are no switched credentials to survive membership or ownership removal, voluntary departure, automatic changes, suspension, deactivation, anonymization, deletion, revert or group deletion. Routes, auth variants, jobs, migrations and fallbacks contain no issuance path."}
      ],
      "summary": "Switch and device tables exist, but no team switch or team credential issuance is wired into the product."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:991","note":"Writer edits go straight to PostRevisor even with review enabled. No pending edit is stored for approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:137","note":"The settings and proposal endpoints check manager or staff status. Generic queued approval checks team and proposal state without checking whether the approver is staff or a team manager."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:991","note":"The reachable delegated raw edit path applies neither pending review nor a writer refusal for cookie, API-key or user-API-key callers."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:494","note":"Delegated edits use the team as editor and do not force a new version, so same-editor changes can fold into the editing grace period."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/controllers/team_accounts_controller.rb:74","note":"Proposal decisions persist the approver alongside the writer. Generic queued approval links the proposal to the post and records the approver through reviewable transition history. Both writes are unconditional on those paths, including API calls and retries that succeed. No pending-edit, worker, migration or fallback approval path exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:986","note":"The published-post edit branch accepts writers and has no review-required check."}
      ],
      "summary": "The proposal queue publishes team posts, and writers can edit their text directly after publication."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "- **FR-21.** Every team post records the person who wrote it. Team posts show a small \"written by @alice\" line under the post to people who can see the team group's members, so the team can see at a glance who is handling what (§5.5).",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"app/services/team_accounts/submit.rb:40","note":"Writer records have no output path in post or topic JSON, the Team tab, history, notifications, user activity or user_actions, author search or webhooks. Jobs, migrations, retries and legacy or fallback serializers provide no attribution export."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:991","note":"Revisions use the team as editor at persistence. The implementation does not retain the writer in PostRevision.user_id and substitute the team on read."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"app/controllers/posts_controller.rb:991","note":"Delegated update, including wiki raw edits and API callers, supplies the team to PostRevisor for the last editor and revision user and stores the actor separately in TeamEdit. Revision and last-editor responses omit TeamEdit. No alternate route, worker, migration or fallback writes delegated revisions."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"app/services/team_accounts/submit.rb:41","note":"Writer attribution is recorded internally. Post and topic JSON, the Team tab, revisions, notifications, activity, author search, webhooks and retry or fallback responses omit the writer. The metrics worker paths expose aggregate counts only."}
      ],
      "summary": "Revision responses exist and delegated revisions use the team identity, while the requested writer display was omitted."
    }
  ]
}
```