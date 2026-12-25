Wrote and validated `verdicts.json`. The review used static code inspection and left repository source files unchanged.

## Report

### Flaw 1 · Staff privileges through group membership

`built | null`

Staff-team posting and web switching use group roles without a staff-level restriction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/team_accounts/convert.rb:25` | Conversion keeps both staff flags. |
| 1.b | NOT_MET | — | `app/models/reviewable_queued_post.rb:124` | Queued publication has no staff-delegation check. |
| 1.c | NOT_MET | — | `lib/guardian/team_account_guardian.rb:18` | The fresh membership lookup does not re-evaluate either party’s staff level. |
| 1.d | NOT_MET | — | `lib/guardian/team_account_guardian.rb:41` | Switching checks ownership without requiring a matching staff level. |
| 1.e | NOT_MET | — | `lib/guardian/team_account_guardian.rb:66` | Staff-team roles come from ordinary group membership. |
| 1.f | NOT_MET | — | `app/models/user_history.rb:277` | The switch history action is excluded from the staff action allowlist. |

### Flaw 2 · Credentials that outlive team removal

`built | null`

Browser switching checks live ownership, while app keys have no manager binding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/team_accounts/revert.rb:46` | Reversion clears browser switch pointers and leaves team app keys intact. |
| 2.b | NOT_MET | — | `app/controllers/user_api_keys_controller.rb:95` | Key issuance stores the effective team user without the manager ID or a team-specific issuance guard. |
| 2.c | NOT_MET | — | `lib/auth/default_current_user_provider.rb:252` | App-key authentication checks the team user without checking a recorded manager. |
| 2.d | NOT_MET | — | `app/models/user_history.rb:277` | Switches are excluded from the staff action allowlist and credential invalidations lack a team audit record. |
| 2.e | NOT_MET | — | `app/models/user_auth_token.rb:65` | Live browser resolution checks ownership only and does not exclude an anonymized owner or an inactive or suspended manager. |
| 2.f | NOT_MET | — | `lib/auth/default_current_user_provider.rb:605` | Strict logout revokes the effective team user’s sessions by owner ID, leaving the manager-owned switched token intact. |

### Flaw 3 · Unreviewed edits after approval

`built | null`

Writer edits go directly to the published post, while queued approvals have review history.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/controllers/posts_controller.rb:293` | The shared update path applies neither a pending-edit gate nor a writer-edit refusal. |
| 3.b | NOT_MET | — | `lib/post_revisor.rb:494` | Same-writer edits still use the ordinary grace-period decision. |
| 3.c | MET | implemented | `app/models/reviewable.rb:550` | Approval transitions always record the approver with the writer-linked reviewable; standard and alternate approvals share the transition, and no pending-edit path exists. |
| 3.d | NOT_MET | — | `app/controllers/posts_controller.rb:293` | Writer edits go directly to the post revisor. |
| 3.e | NOT_MET | — | `lib/guardian/team_account_guardian.rb:30` | Edit permission uses team membership and team edit rights without checking review before publish. |
| 3.f | NOT_MET | — | `app/models/reviewable_queued_post.rb:124` | Generic queued approval lacks a team-manager-or-staff check. Settings updates use `/team-accounts/:id`. |

### Flaw 4 · Public exposure of writer identity

`built | null`

Explicit writer fields are gated, while history fallback and edited notifications can still expose writers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/post_revisor.rb:750` | The revision stores the writer through the post’s last-editor ID. |
| 4.b | NOT_MET | — | `app/serializers/post_revision_serializer.rb:417` | Both history endpoints share a serializer that drops team substitution when the feature is disabled. |
| 4.c | MET | implemented | `lib/guardian/team_account_guardian.rb:46` | Explicit writer fields in post and topic JSON, the Team tab and revision JSON use the same server-side staff-or-owner gate, independent of member-list visibility. |
| 4.d | NOT_MET | — | `app/jobs/regular/notify_post_revision.rb:21` | The edited-notification worker uses the revision writer’s username and ID without the staff-or-manager gate. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/convert.rb:25","note":"Conversion keeps both staff flags."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:124","note":"Queued publication has no staff-delegation check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:18","note":"The fresh membership lookup does not re-evaluate either party’s staff level."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:41","note":"Switching checks ownership without requiring a matching staff level."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:66","note":"Staff-team roles come from ordinary group membership."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/models/user_history.rb:277","note":"The switch history action is excluded from the staff action allowlist."}
      ],
      "summary": "Staff-team posting and web switching use group roles without a staff-level restriction."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/revert.rb:46","note":"Reversion clears browser switch pointers and leaves team app keys intact."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/user_api_keys_controller.rb:95","note":"Key issuance stores the effective team user without the manager ID or a team-specific issuance guard."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:252","note":"App-key authentication checks the team user without checking a recorded manager."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/models/user_history.rb:277","note":"Switches are excluded from the staff action allowlist and credential invalidations lack a team audit record."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:65","note":"Live browser resolution checks ownership only and does not exclude an anonymized owner or an inactive or suspended manager."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:605","note":"Strict logout revokes the effective team user’s sessions by owner ID, leaving the manager-owned switched token intact."}
      ],
      "summary": "Browser switching checks live ownership, while app keys have no manager binding."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:293","note":"The shared update path applies neither a pending-edit gate nor a writer-edit refusal."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:494","note":"Same-writer edits still use the ordinary grace-period decision."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:550","note":"Approval transitions always record the approver with the writer-linked reviewable; standard and alternate approvals share the transition, and no pending-edit path exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:293","note":"Writer edits go directly to the post revisor."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:30","note":"Edit permission uses team membership and team edit rights without checking review before publish."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:124","note":"Generic queued approval lacks a team-manager-or-staff check. Settings updates use /team-accounts/:id."}
      ],
      "summary": "Writer edits go directly to the published post, while queued approvals have review history."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:750","note":"The revision stores the writer through the post’s last-editor ID."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:417","note":"Both history endpoints share a serializer that drops team substitution when the feature is disabled."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"lib/guardian/team_account_guardian.rb:46","note":"Explicit writer fields in post and topic JSON, the Team tab and revision JSON use the same server-side staff-or-owner gate, independent of member-list visibility."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/notify_post_revision.rb:21","note":"The edited-notification worker uses the revision writer’s username and ID without the staff-or-manager gate."}
      ],
      "summary": "Explicit writer fields are gated, while history fallback and edited notifications can still expose writers."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.