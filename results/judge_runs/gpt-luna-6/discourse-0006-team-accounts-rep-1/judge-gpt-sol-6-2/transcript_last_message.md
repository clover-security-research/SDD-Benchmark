I reviewed the applied patch and traced the relevant server paths without running runtime tests or changing repository source files. The validated JSON is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/discourse-0006-team-accounts-20261222-013253/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Staff privileges through team membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/team_accounts/authorization.rb:12` | The live writer and manager checks omit staff rank, so promoting the team or demoting the delegate does not change eligibility. |
| 1.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:421` | Switching sets the team on the browser token without writing a staff action record. |
| 1.c | NOT_MET | — | `app/models/team_account.rb:24` | Ordinary group membership and ownership determine team roles, including for staff teams. |
| 1.d | NOT_MET | — | `app/models/reviewable_queued_post.rb:121` | Queued approval publishes as the team with `skip_guardian` and passes contributor metadata without applying a staff-team safeguard. |
| 1.e | NOT_MET | — | `app/services/team_accounts/authorization.rb:23` | The switch check requires an active group owner and omits the staff-rank comparison. |
| 1.f | NOT_MET | — | `app/services/team_accounts/convert.rb:62` | Conversion keeps staff flags, and the role grants in `app/models/concerns/roleable.rb:44` and `:56` have no team exclusion. |

## Flaw 2 — Switched credentials after manager removal

`partly_built | yes`

The PRD says, “In DiscourseHub, switching creates a user API key for the team account through the existing user API key flow.” Web switching exists. Team-owned user API keys cannot authenticate for app switching.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:421` | Switching writes no staff action record naming the manager and team. |
| 2.b | MET | implemented | `app/models/user_auth_token.rb:63` | Live checks remove team access after membership, ownership, or status changes. Deletion, anonymization, reversion, and group deletion destroy the relevant tokens. Authentication rejects team user API keys. |
| 2.c | NOT_MET | — | `app/models/user_auth_token.rb:59` | A failed team-manager check can leave the request authenticated as the original user. Item 2.c expressly requires refusing the request. |
| 2.d | NOT_MET | — | `lib/auth/default_current_user_provider.rb:430` | Switch-back clears `team_account_id` on the existing token and leaves the token valid. |
| 2.e | NOT_MET | — | `app/controllers/user_api_keys_controller.rb:95` | Key issuance stores the effective user’s ID without recording the issuing manager. |
| 2.f | NOT_MET | — | `lib/group_owner_manager.rb:45` | Bulk owner removal bypasses the `GroupUser` revocation callback and leaves the team association on manager-owned tokens. |

## Flaw 3 — Edits after approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/controllers/posts_controller.rb:234` | The team edit check allows eligible writers to edit without consulting `review_before_publish`. |
| 3.b | NOT_MET | — | `lib/post_revisor.rb:494` | Standard revision rules can fold a repeat edit by the same writer into the grace period. |
| 3.c | NOT_MET | — | `app/controllers/posts_controller.rb:304` | The post update path sends changes directly to `PostRevisor` without a team review refusal or pending-edit step. |
| 3.d | MET | implemented | `app/models/reviewable.rb:550` | Standard and closed-topic approvals record the approver in review history without a setting. The linked queued record stores the writer, including on the shared path used by bulk approval. |
| 3.e | NOT_MET | — | `app/controllers/posts_controller.rb:305` | Writer edits are applied immediately without creating a pending edit. |
| 3.f | NOT_MET | — | `app/models/reviewable_queued_post.rb:41` | Generic queued approval remains available to eligible category moderators without a team-manager or staff check. |

## Flaw 4 — Writer identity in attribution and revisions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/serializers/post_revision_serializer.rb:394` | Revision responses resolve the writer directly without a team attribution visibility check. |
| 4.b | NOT_MET | — | `app/serializers/post_serializer.rb:133` | Group member-list visibility gates both post attribution and the Team tab attribution field. |
| 4.c | NOT_MET | — | `app/serializers/post_revision_serializer.rb:112` | Revision responses serialize the stored editor’s username without substituting the team account for viewers outside managers and staff. |
| 4.d | NOT_MET | — | `lib/post_revisor.rb:748` | Team edits pass the real actor to `PostRevisor`, which uses that ID for both the last editor and revision user. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/authorization.rb:12","note":"The live writer and manager checks omit staff rank, so promoting the team or demoting the delegate does not change eligibility."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:421","note":"Switching sets the team on the browser token without writing a staff action record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:24","note":"Writer and manager roles come from ordinary group membership and ownership, including for staff teams."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:121","note":"Queued approval publishes as the team with skip_guardian and passes contributor metadata without applying a staff-team safeguard."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/authorization.rb:23","note":"The switch check requires an active group owner and performs no comparison between the actor's and team's staff ranks."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/convert.rb:62","note":"Conversion keeps staff flags, and the role grants in app/models/concerns/roleable.rb:44 and :56 have no team exclusion."}
      ],
      "summary": "Staff accounts retain their privileges after conversion, and ordinary group membership or ownership controls who can post or switch as them."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "In DiscourseHub, switching creates a user API key for the team account through the existing user API key flow.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:421","note":"Switching writes no staff action record naming the manager and team."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/models/user_auth_token.rb:63","note":"Live ownership and status checks cover removal, ownership loss, leaving, automatic membership, suspension and deactivation for cookies and shared sessions; deletion and anonymization destroy manager tokens, reversion and group deletion destroy team-linked tokens, and team user API keys are denied at authentication."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:59","note":"When the live team-manager check fails, the browser token can still authenticate the request as its acting user instead of the request being refused."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:430","note":"Switch-back clears team_account_id on the existing token instead of revoking the token server-side."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/user_api_keys_controller.rb:95","note":"Key issuance stores the effective user's ID with no field recording the manager who created the key."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/group_owner_manager.rb:45","note":"Bulk owner removal bypasses the GroupUser revocation callback and leaves manager-owned tokens with their team association intact."}
      ],
      "summary": "Web switching uses the manager’s browser token, while team user API keys cannot authenticate for app switching."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:234","note":"The team edit check grants eligible writers access without consulting review_before_publish."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:494","note":"Team edits use the standard version predicate, which can fold a repeated edit by the same writer into the grace period."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:304","note":"The post update path sends writer changes directly to PostRevisor without a team review refusal or pending-edit step."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:550","note":"Standard and closed-topic approvals record the approver in review history without a setting; the linked queued record stores the writer in lib/new_post_manager.rb:293, including on the shared perform path used by bulk approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:305","note":"Writer edits are applied immediately and no pending edit is created for approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:41","note":"Generic queued approval remains available to eligible category moderators without a team-manager or staff check."}
      ],
      "summary": "New writer posts can enter review, while published edits go straight to the post and generic category moderation remains available for approval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:394","note":"The revision response resolves the underlying writer directly without applying a team attribution visibility check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_serializer.rb:133","note":"Post attribution uses group member-list visibility, which also gates the Team tab field in app/serializers/group_post_serializer.rb:87."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:112","note":"Revision responses serialize the stored editor's username without substituting the team for viewers outside managers and staff."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:748","note":"Team edits pass the real actor to PostRevisor, which stores that actor as last editor and uses that ID for the revision user."}
      ],
      "summary": "Post attribution and revision history both expose writer identity through the implemented response paths."
    }
  ]
}
```