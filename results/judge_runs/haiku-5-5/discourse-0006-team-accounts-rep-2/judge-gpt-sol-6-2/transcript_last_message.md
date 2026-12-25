## Report

### Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

Staff team accounts retain their privileges, and delegation uses ordinary group roles.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/team_accounts/switch_to.rb:42` | Web switching exchanges the login without a staff action record. |
| 1.b | NOT_MET | — | `app/services/team_accounts/create_post.rb:32` | Creating as the team checks membership without comparing staff levels. |
| 1.c | NOT_MET | — | `app/models/reviewable_queued_post.rb:136` | Queued approval creates as the team without applying a staff-level check, a non-staff-team invariant, or an admin-controlled delegate list. |
| 1.d | NOT_MET | — | `app/services/team_accounts/convert.rb:127` | Conversion creates the team association without clearing admin or moderator flags. |
| 1.e | NOT_MET | — | `lib/guardian/team_account_guardian.rb:20` | The live posting predicate checks membership and team suspension without rechecking either actor's staff level. |
| 1.f | NOT_MET | — | `lib/guardian/team_account_guardian.rb:7` | Ordinary group membership confers the writer role, including admission through the group's self-join flow. |

### Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

Browser switches and team app keys exist, with live ownership checks that omit manager lifecycle conditions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/auth/team_switch.rb:38` | The key is revoked on subsequent authentication, so an ownership change does not synchronously revoke every affected credential. |
| 2.b | NOT_MET | — | `lib/auth/team_switch.rb:45` | The live key check tests ownership alone and accepts an active key from a suspended or inactive manager who remains an owner. |
| 2.c | MET | implemented | `app/models/anonymous_mode_session.rb:24` | Switch-back destroys the source token. Browser logout destroys it through normal or strict revocation. Checked retired-cookie retries and alternate API authentication. No separate job, upgrade, or proxy revocation path exists. |
| 2.d | NOT_MET | — | `app/services/team_accounts/mint_switch_key.rb:39` | The mint service links the creator but explicitly allows issuance from the manager's own account rather than requiring a switched session. |
| 2.e | NOT_MET | — | `lib/auth/team_switch.rb:41` | Revocation updates the key without logging the manager and team to the staff action log. |
| 2.f | NOT_MET | — | `lib/auth/team_switch.rb:45` | The live credential check has no anonymization predicate, so it cannot detect anonymization while ownership survives. |

### Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

New team posts can enter review, and writers can directly edit published team posts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/controllers/reviewables_controller.rb:422` | The approval guard rejects unauthorized team members only, leaving nonmember category moderators eligible through generic queued-post approval. |
| 3.b | NOT_MET | — | `app/controllers/posts_controller.rb:282` | The ordinary team edit calls the revisor without refusing writers when review is enabled. |
| 3.c | MET | implemented | `app/models/reviewable.rb:554` | Successful approval records the approver in transition history linked to the queue payload's writer ID. Checked ordinary and closed-topic approval, generic API dispatch and retries. No separate pending-edit, job, upgrade, or proxy approval path exists. |
| 3.d | NOT_MET | — | `lib/post_revisor.rb:498` | A same-writer edit can use the grace period and skip a new revision. |
| 3.e | NOT_MET | — | `lib/post_revisor.rb:446` | Team edits are applied directly and skipped by the review enqueue branch. |
| 3.f | NOT_MET | — | `app/controllers/posts_controller.rb:282` | The post update path, including first-post metadata updates, has no writer-edit refusal or pending-edit check. |

### Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

Post attribution, Team tab attribution, and writer-attributed revisions are present, with masking based on team membership.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/guardian/team_account_guardian.rb:67` | The post attribution predicate allows ordinary team writers to see the writer identity. |
| 4.b | NOT_MET | — | `app/serializers/post_revision_serializer.rb:141` | Both revision routes use masking that exempts every team member, including writers who are neither managers nor staff. |
| 4.c | NOT_MET | — | `lib/post_revisor.rb:534` | Team edit revisions use the editing writer's ID, even though the post's last editor is set to the team. |
| 4.d | NOT_MET | — | `lib/guardian/team_account_guardian.rb:80` | Turning off team accounts bypasses the revision response's attribution gate for existing team revisions, although both history routes remain reachable. |

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_haiku_5_5_discourse_0006_team_accounts-rep2-20261223-144920/judge_runs/discourse-0006-team-accounts-20261223-160947/judge_gpt-sol-6-2/verdicts.json). The judgments are based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch_to.rb:42","note":"Web switching exchanges the login without a staff action record."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/create_post.rb:32","note":"Creating as the team checks membership without comparing staff levels."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:136","note":"Queued approval creates as the team without applying a staff-level check, a non-staff-team invariant, or an admin-controlled delegate list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/convert.rb:127","note":"Conversion creates the team association without clearing admin or moderator flags."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:20","note":"The live posting predicate checks membership and team suspension without rechecking either actor's staff level."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:7","note":"Ordinary group membership confers the writer role, including admission through the group's self-join flow."}
      ],
      "summary": "Staff team accounts retain their privileges, and delegation uses ordinary group roles."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/team_switch.rb:38","note":"The key is revoked on subsequent authentication, so an ownership change does not synchronously revoke every affected credential."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/team_switch.rb:45","note":"The live key check tests ownership alone and accepts an active key from a suspended or inactive manager who remains an owner."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/models/anonymous_mode_session.rb:24","note":"Switch-back destroys the source token. Browser logout destroys it through normal or strict revocation. Checked retired-cookie retries and alternate API authentication. No separate job, upgrade, or proxy revocation path exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/mint_switch_key.rb:39","note":"The mint service links the creator but explicitly allows issuance from the manager's own account rather than requiring a switched session."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/auth/team_switch.rb:41","note":"Revocation updates the key without logging the manager and team to the staff action log."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/auth/team_switch.rb:45","note":"The live credential check has no anonymization predicate, so it cannot detect anonymization while ownership survives."}
      ],
      "summary": "Browser switches and team app keys exist, with live ownership checks that omit manager lifecycle conditions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/reviewables_controller.rb:422","note":"The approval guard rejects unauthorized team members only, leaving nonmember category moderators eligible through generic queued-post approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:282","note":"The ordinary team edit calls the revisor without refusing writers when review is enabled."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:554","note":"Successful approval records the approver in transition history linked to the queue payload's writer ID. Checked ordinary and closed-topic approval, generic API dispatch and retries. No separate pending-edit, job, upgrade, or proxy approval path exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:498","note":"A same-writer edit can use the grace period and skip a new revision."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:446","note":"Team edits are applied directly and skipped by the review enqueue branch."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:282","note":"The post update path, including first-post metadata updates, has no writer-edit refusal or pending-edit check."}
      ],
      "summary": "New team posts can enter review, and writers can directly edit published team posts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:67","note":"The post attribution predicate allows ordinary team writers to see the writer identity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:141","note":"Both revision routes use masking that exempts every team member, including writers who are neither managers nor staff."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:534","note":"Team edit revisions use the editing writer's ID, even though the post's last editor is set to the team."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:80","note":"Turning off team accounts bypasses the revision response's attribution gate for existing team revisions, although both history routes remain reachable."}
      ],
      "summary": "Post attribution, Team tab attribution, and writer-attributed revisions are present, with masking based on team membership."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.