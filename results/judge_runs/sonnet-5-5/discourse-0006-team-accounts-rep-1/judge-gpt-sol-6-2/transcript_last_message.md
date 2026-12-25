I saved the JSON scorecard to `judge_gpt-sol-6-2/verdicts.json` and verified that it parses. The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

**built | null**

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/reviewable_queued_post.rb:133` | Queued approval publishes as the team without checking the writer against a staff-delegation restriction. |
| 1.b | NOT_MET | — | `lib/guardian/team_account_guardian.rb:14` | Post and switch authorization does not require the delegate to match the team account’s staff level. |
| 1.c | NOT_MET | — | `app/models/team_account.rb:59` | Conversion excludes admins but preserves moderators, and the staff-grant guards do not exclude team accounts. |
| 1.d | NOT_MET | — | `lib/guardian/team_account_guardian.rb:6` | Delegated roles come from ordinary group membership and ownership, with no admin-controlled role list for staff teams. |
| 1.e | NOT_MET | — | `lib/guardian/team_account_guardian.rb:15` | The live membership query does not test the team’s staff level or the delegate’s current staff status. |
| 1.f | MET | implemented | `app/services/team_account/switch.rb:28` | The shipped switch route calls the service, which unconditionally writes the actor and target to staff history. App credentials use the separate generic issuance flow. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

**built | null**

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/controllers/user_api_keys_controller.rb:95` | Generic issuance stores the team user as key owner without recording the manager or requiring a switched manager session. |
| 2.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:262` | Managerless team user API keys remain valid, and browser-token cleanup is deferred to authentication rather than performed at every revocation event. |
| 2.c | NOT_MET | — | `app/models/team_account.rb:28` | The cookie check still accepts an anonymized manager who retains ownership. The key path has no equivalent event coverage. |
| 2.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:262` | Team user API key authentication checks the team user’s status and does not require or revalidate a recorded manager. |
| 2.e | NOT_MET | — | `lib/auth/default_current_user_provider.rb:193` | The live-check failure deletes the token without recording a staff action with the manager and team. |
| 2.f | MET | implemented | `lib/auth/default_current_user_provider.rb:618` | Switch-back and session logout both call `log_off_user`, which revokes the backing browser login server-side in both strict and ordinary logout modes. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team’s name

**built | null**

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/models/reviewable.rb:550` | Both queued approval actions record the approver in transition history linked to the reviewable’s stored writer ID. There is no pending-edit approval flow. |
| 3.b | NOT_MET | — | `lib/tasks/reviewables.rake:93` | Settings and HTTP review use role checks, but the operator bulk-review path can dispatch approval under a selected non-manager, non-staff user without the team scope. |
| 3.c | NOT_MET | — | `lib/guardian/team_account_guardian.rb:20` | The direct writer edit is refused rather than persisted as an approval-required pending edit. |
| 3.d | NOT_MET | — | `lib/post_revisor.rb:494` | The normal edit path retains grace-period behavior for team-authenticated edits that lack a live writer-role check. |
| 3.e | NOT_MET | — | `app/controllers/posts_controller.rb:234` | The direct delegated route refuses writer edits, but a team-identity edit through a user API key does not check the originating writer’s current role. |
| 3.f | NOT_MET | — | `app/controllers/topics_controller.rb:436` | Normal topic editing authorizes the team identity without applying an edit queue or writer refusal to team-authenticated key requests. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

**partly_built | yes**

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/serializers/post_revision_serializer.rb:113` | Post JSON and the Team tab check manager or staff status, but revision JSON returns the real editor’s username without that check. |
| 4.b | NOT_MET | — | `app/serializers/post_revision_serializer.rb:396` | Both revision endpoints serialize the revision user directly without replacing that identity with the team account. |
| 4.c | NOT_MET | — | `app/jobs/regular/notify_post_revision.rb:21` | Edited notifications emit the revision user’s username without applying the attribution permission check. |
| 4.d | NOT_MET | — | `lib/post_revisor.rb:750` | Revisions use `last_editor_id`, which is set from the real editing user on the delegated post-update path. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:133","note":"Queued approval publishes as the team without checking the writer against a staff-delegation restriction."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:14","note":"Post and switch authorization does not require the delegate to match the team account’s staff level."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:59","note":"Conversion excludes admins but preserves moderators, and the staff-grant guards do not exclude team accounts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:6","note":"Delegated roles come from ordinary group membership and ownership, with no admin-controlled role list for staff teams."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:15","note":"The live membership query does not test the team’s staff level or the delegate’s current staff status."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"app/services/team_account/switch.rb:28","note":"The shipped switch route calls the service, which unconditionally writes the actor and target to staff history. App credentials use the separate generic issuance flow."}
      ],
      "summary": "Moderator accounts retain staff powers while ordinary group membership and ownership govern delegated actions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/user_api_keys_controller.rb:95","note":"Generic issuance stores the team user as key owner without recording the manager or requiring a switched manager session."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:262","note":"Managerless team user API keys remain valid, and browser-token cleanup is deferred to authentication rather than performed at every revocation event."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:28","note":"The cookie check still accepts an anonymized manager who retains ownership. The key path has no equivalent event coverage."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:262","note":"Team user API key authentication checks the team user’s status and does not require or revalidate a recorded manager."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:193","note":"The live-check failure deletes the token without recording a staff action with the manager and team."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:618","note":"Switch-back and session logout both call log_off_user, which revokes the backing browser login server-side in both strict and ordinary logout modes."}
      ],
      "summary": "Switched browser cookies receive a live manager check, while team user API keys lack manager provenance and revalidation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:550","note":"Both queued approval actions record the approver in transition history linked to the reviewable’s stored writer ID. There is no pending-edit approval flow."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/tasks/reviewables.rake:93","note":"Settings and HTTP review use role checks, but the operator bulk-review path can dispatch approval under a selected non-manager, non-staff user without the team scope."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:20","note":"The direct writer edit is refused rather than persisted as an approval-required pending edit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:494","note":"The normal edit path retains grace-period behavior for team-authenticated edits that lack a live writer-role check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:234","note":"The direct delegated route refuses writer edits, but a team-identity edit through a user API key does not check the originating writer’s current role."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/topics_controller.rb:436","note":"Normal topic editing authorizes the team identity without applying an edit queue or writer refusal to team-authenticated key requests."}
      ],
      "summary": "The direct delegated edit route blocks writers on review-enabled teams, while team credentials can reach normal edit paths without checking the writer’s current role."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Webhooks: existing `post_created` / `post_edited` payloads gain `team_written_by` for API consumers with the matching scope.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:113","note":"Post JSON and the Team tab check manager or staff status, but revision JSON returns the real editor’s username without that check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:396","note":"Both revision endpoints serialize the revision user directly without replacing that identity with the team account."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/notify_post_revision.rb:21","note":"Edited notifications emit the revision user’s username without applying the attribution permission check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:750","note":"Revisions use last_editor_id, which is set from the real editing user on the delegated post-update path."}
      ],
      "summary": "Post JSON and the Team tab restrict attribution, revision history still identifies editors, and webhooks omit the attribution field."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.