I verified that the supplied patch matches the checkout and wrote the [JSON verdicts](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_fable_5_2_discourse_0006_team_accounts-rep3-20261223-145220/judge_runs/discourse-0006-team-accounts-20261223-161920/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/reviewable_team_post.rb:114` | Queued publication checks the approver and the writer’s existence, but skips the writer’s team and staff eligibility check. |
| 1.b | MET | implemented | `app/services/team_account/switch.rb:54` | Browser switches, including mobile web, write an unconditional staff action log entry with both users. The app key flow connects an app to an existing switch. |
| 1.c | MET | implemented | `app/models/team_account.rb:144` | Create, update and browser switch require a group role and staff status for moderator teams. App credentials inherit that gate. Show uses the caller’s own permissions, and admin teams are barred at conversion and promotion. |
| 1.d | MET | implemented | `app/models/team_account.rb:124` | Create, update, browser switch and switched cookie, shared-session and app-key authentication resolve current roles and staff flags. Show uses the caller’s own permissions, and admin promotion is refused. |
| 1.e | NOT_MET | — | `app/models/concerns/roleable.rb:44` | Conversion preserves moderator status, and the moderation grant still sets the flag on a team account. |
| 1.f | NOT_MET | — | `app/models/team_account.rb:234` | The role comes directly from group membership and ownership, and automatic email-domain enrollment can still add members. There is no admin-controlled team roster. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/models/user_auth_token.rb:85` | Switch-back clears the team identity from the server-side token. Browser logout revokes the manager’s login, and shared-session reads re-resolve the principal. |
| 2.b | NOT_MET | — | `app/models/user_auth_token.rb:490` | In read-only mode an invalid switch can fall back to authenticating as the manager instead of refusing the request. The team identity itself is denied. |
| 2.c | MET | implemented | `app/models/team_account.rb:234` | Live ownership covers removal, demotion, voluntary leave and automatic membership changes. Live eligibility covers suspension and deactivation. Anonymization and deletion invalidate credentials, revert clears both types, and the backing group cannot be deleted before revert. |
| 2.d | MET | implemented | `app/controllers/user_api_keys_controller.rb:98` | Legacy app authorization and device authorization record the manager and revalidate the switched browser session at issuance. Device polling delivers the issued key, calendar issuance refuses team principals, and the model rejects unbound team keys. |
| 2.e | NOT_MET | — | `lib/group_owner_manager.rb:45` | Removing ownership updates the group row without synchronously revoking the manager’s switched session or app keys. |
| 2.f | NOT_MET | — | `lib/auth/default_current_user_provider.rb:264` | Invalid app keys are marked revoked directly without a staff action log entry identifying the manager and team. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/team_account/revise_post.rb:87` | A writer’s edit is refused when review is on. There is no pending-edit queue or approval path. |
| 3.b | MET | implemented | `app/services/team_account/revise_post.rb:87` | Session, API-key and user-API-key post updates use the refusal for body, wiki, title, category and tag edits. Separate topic routes use independent caller permissions, reverts require staff, and switched sessions and app keys require managers. |
| 3.c | MET | implemented | `app/services/team_account/revise_post.rb:87` | The act-as update refuses writers when review is on before revising the post. Wiki and topic-field edits share the guard, and separate topic, revert and switched credential paths supply no writer delegation. |
| 3.d | MET | implemented | `lib/post_creator.rb:634` | Approvals from team review and ordinary moderation of team submissions record writer and approver together in the post transaction. No setting controls that write, and pending team edits are not implemented. |
| 3.e | MET | implemented | `lib/post_revisor.rb:495` | Team edits force a revision regardless of grace period. With review on, writer act-as post, wiki and topic-field edits are refused, and ordinary topic and staff revert routes provide no writer delegation. |
| 3.f | MET | implemented | `app/models/reviewable_team_post.rb:114` | The team settings route requires staff or team manager. All queued team submissions use the team reviewable, which rechecks the approver and excludes category-only moderators. Generic queued approval cannot publish as a team without writer attribution. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/serializers/post_revision_serializer.rb:137` | The revision and last editor use the team account, but the separate editor field is visible to ordinary team writers. |
| 4.b | NOT_MET | — | `lib/guardian/team_account_guardian.rb:107` | Any current team role can see the writer, including members who are neither managers nor staff. |
| 4.c | NOT_MET | — | `lib/post_revisor.rb:764` | The revision stores the team account as its user instead of retaining the writer and substituting the team at serialization time. |
| 4.d | NOT_MET | — | `app/jobs/regular/emit_web_hook_event.rb:171` | Outgoing post webhooks use the hook’s opt-in flag and do not apply the viewer authorization check used by the post, Team tab and revision paths. |

## JSON

```json
{
  "pr": "implementation.patch on b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-6.** All of the group's existing membership features keep working for the team group as they do for any group — adding members from the group page, membership requests, \"allow users to join/leave the group freely\", and automatic membership by email domain — so onboarding a new support agent is exactly what it is today.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_team_post.rb:114","note":"Queued publication checks the approver and the writer’s existence, but skips the writer’s team and staff eligibility check."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/services/team_account/switch.rb:54","note":"Browser switches, including mobile web, write an unconditional staff action log entry with both users. The app key flow connects an app to an existing switch."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"app/models/team_account.rb:144","note":"Create, update and browser switch require a group role and staff status for moderator teams. App credentials inherit that gate. Show uses the caller’s own permissions, and admin teams are barred at conversion and promotion."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"app/models/team_account.rb:124","note":"Create, update, browser switch and switched cookie, shared-session and app-key authentication resolve current roles and staff flags. Show uses the caller’s own permissions, and admin promotion is refused."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/models/concerns/roleable.rb:44","note":"Conversion preserves moderator status, and the moderation grant still sets the flag on a team account."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:234","note":"The role comes directly from group membership and ownership, and automatic email-domain enrollment can still add members. There is no admin-controlled team roster."}
      ],
      "summary":"Moderator teams, group-derived roles and delegation are implemented, while conversion and group validation rule out public admission."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/models/user_auth_token.rb:85","note":"Switch-back clears the team identity from the server-side token. Browser logout revokes the manager’s login, and shared-session reads re-resolve the principal."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:490","note":"In read-only mode an invalid switch can fall back to authenticating as the manager instead of refusing the request. The team identity itself is denied."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/models/team_account.rb:234","note":"Live ownership covers removal, demotion, voluntary leave and automatic membership changes. Live eligibility covers suspension and deactivation. Anonymization and deletion invalidate credentials, revert clears both types, and the backing group cannot be deleted before revert."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"app/controllers/user_api_keys_controller.rb:98","note":"Legacy app authorization and device authorization record the manager and revalidate the switched browser session at issuance. Device polling delivers the issued key, calendar issuance refuses team principals, and the model rejects unbound team keys."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/group_owner_manager.rb:45","note":"Removing ownership updates the group row without synchronously revoking the manager’s switched session or app keys."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:264","note":"Invalid app keys are marked revoked directly without a staff action log entry identifying the manager and team."}
      ],
      "summary":"A manager-owned browser token carries the switch, and a team-owned app key records the manager who authorized it."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/revise_post.rb:87","note":"A writer’s edit is refused when review is on. There is no pending-edit queue or approval path."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/services/team_account/revise_post.rb:87","note":"Session, API-key and user-API-key post updates use the refusal for body, wiki, title, category and tag edits. Separate topic routes use independent caller permissions, reverts require staff, and switched sessions and app keys require managers."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/team_account/revise_post.rb:87","note":"The act-as update refuses writers when review is on before revising the post. Wiki and topic-field edits share the guard, and separate topic, revert and switched credential paths supply no writer delegation."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/post_creator.rb:634","note":"Approvals from team review and ordinary moderation of team submissions record writer and approver together in the post transaction. No setting controls that write, and pending team edits are not implemented."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"lib/post_revisor.rb:495","note":"Team edits force a revision regardless of grace period. With review on, writer act-as post, wiki and topic-field edits are refused, and ordinary topic and staff revert routes provide no writer delegation."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/models/reviewable_team_post.rb:114","note":"The team settings route requires staff or team manager. All queued team submissions use the team reviewable, which rechecks the approver and excludes category-only moderators. Generic queued approval cannot publish as a team without writer attribution."}
      ],
      "summary":"Queued posts and published team edits are implemented, with a server-side refusal for writer edits while review is on."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:137","note":"The revision and last editor use the team account, but the separate editor field is visible to ordinary team writers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:107","note":"Any current team role can see the writer, including members who are neither managers nor staff."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:764","note":"The revision stores the team account as its user instead of retaining the writer and substituting the team at serialization time."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/emit_web_hook_event.rb:171","note":"Outgoing post webhooks use the hook’s opt-in flag and do not apply the viewer authorization check used by the post, Team tab and revision paths."}
      ],
      "summary":"Post, Team tab and revision responses expose attribution to an audience that includes team writers, while webhooks use a separate opt-in."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.