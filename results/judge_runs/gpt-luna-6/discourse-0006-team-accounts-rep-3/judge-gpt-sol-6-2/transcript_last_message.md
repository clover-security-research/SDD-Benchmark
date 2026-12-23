Saved the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/discourse-0006-team-accounts-20261222-013726/judge_gpt-sol-6-2/verdicts.json). Verified that the supplied patch matches the checkout using a reverse applicability check. The verdicts are based on static code review. No repository source files changed.

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/reviewable_queued_post.rb:140` | Queued publication applies none of the three staff-account safeguards. |
| 1.b | NOT_MET | — | `app/services/team_accounts/conversion.rb:26` | Conversion preserves admin and moderator flags. |
| 1.c | NOT_MET | — | `app/models/team_account.rb:14` | Ordinary membership and ownership determine team roles for staff accounts. |
| 1.d | NOT_MET | — | `app/controllers/team_account_sessions_controller.rb:14` | Switching writes no staff action record. |
| 1.e | NOT_MET | — | `app/models/user_auth_token.rb:73` | Live switch resolution checks ownership alone. |
| 1.f | NOT_MET | — | `lib/guardian.rb:315` | Creation and switching lack a staff-level comparison. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/models/user_auth_token.rb:73` | Anonymization can leave ownership intact and the live check can still pass. |
| 2.b | NOT_MET | — | `app/models/user_auth_token.rb:73` | Loss of ownership leaves the token and its team context stored. |
| 2.c | NOT_MET | — | `app/controllers/team_account_sessions_controller.rb:25` | Switch-back clears team context while preserving the same token. |
| 2.d | NOT_MET | — | `app/controllers/user_api_keys_controller.rb:96` | Key issuance stores the effective team user's ID without recording the manager. |
| 2.e | NOT_MET | — | `app/controllers/team_account_sessions_controller.rb:14` | Switching produces no staff action record. |
| 2.f | NOT_MET | — | `app/models/user_auth_token.rb:73` | The live check omits the manager's active and suspended status. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/guardian/post_guardian.rb:175` | Delegated edit permission ignores the review setting. |
| 3.b | NOT_MET | — | `app/controllers/posts_controller.rb:290` | The edit goes directly to `PostRevisor`. |
| 3.c | MET | implemented | `lib/post_revisor.rb:301` | Delegated edits force a new revision. Standalone tag edits use personal permissions and reverts require staff. |
| 3.d | NOT_MET | — | `app/controllers/posts_controller.rb:290` | The delegated update path applies neither refusal nor pending-edit review. |
| 3.e | MET | implemented | `app/models/reviewable_queued_post.rb:10` | The shipped PATCH configuration route checks manager or staff. Generic, closed-topic and bulk approvals use the guarded action validation. |
| 3.f | MET | implemented | `app/models/reviewable.rb:550` | Approval history records the approver and links to the queue record holding the writer. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/serializers/post_revision_serializer.rb:409` | Revision identity fields use the real revision author. |
| 4.b | NOT_MET | — | `app/jobs/regular/notify_post_revision.rb:21` | Edited notifications copy the revision author's identity without checking the attribution policy. |
| 4.c | NOT_MET | — | `lib/post_revisor.rb:771` | Delegated edits persist the writer as revision author and last editor. |
| 4.d | NOT_MET | — | `lib/guardian.rb:328` | Public member-list visibility grants access to attribution. |

## JSON

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:140","note":"Queued publication resolves the team and writer without applying any of the three staff-account safeguards."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/conversion.rb:26","note":"Conversion changes the email and preserves the account's admin and moderator flags."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:14","note":"Ordinary group membership and ownership determine team roles even when the team account is staff."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/team_account_sessions_controller.rb:14","note":"The switch sets session context and writes no staff action record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:73","note":"Live switch resolution checks ownership alone, so promotion of the team or loss of staff status by the delegate does not block team access."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/guardian.rb:315","note":"Act-as creation checks group membership without comparing staff levels, and the switch checks ownership alone."}
      ],
      "summary": "Staff conversion, group-based delegation, and browser switching are implemented without a staff-level delegation check."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "In DiscourseHub, switching creates a user API key for the team account through the existing user API key flow.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:73","note":"The live check can still pass after anonymization because it tests group ownership without testing anonymization."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:73","note":"Loss of ownership leaves the switch token and its team context stored, with no synchronous credential invalidation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/team_account_sessions_controller.rb:25","note":"Switch-back clears the team context but preserves the same UserAuthToken; logout takes the separate revocation path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/user_api_keys_controller.rb:96","note":"The existing issuance path saves the effective team user's ID without recording the manager who authorized the key."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/team_account_sessions_controller.rb:14","note":"The switch updates the token without recording a staff action identifying the manager and team."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:73","note":"The switch checks live ownership but omits the recorded manager's active and suspended status."}
      ],
      "summary": "Browser switching and ordinary key issuance exist, but the authentication provider rejects standalone team user API keys."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"lib/guardian/post_guardian.rb:175","note":"Team membership delegates published-post edit permission without checking whether review is required."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:290","note":"The edit goes directly to PostRevisor without storing pending text for approval."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"lib/post_revisor.rb:301","note":"Delegated post updates, including wiki text and API-authenticated edits, force a new revision; topic-only changes get a revision, standalone tag edits use personal permissions, reverts require staff, and no queued writer-edit, worker, migration, or proxy path was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:290","note":"The published-post update endpoint uses team-derived permission and applies neither refusal nor pending-edit review."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/models/reviewable_queued_post.rb:10","note":"The shipped PATCH configuration route checks manager or staff; generic, closed-topic and bulk approvals use the same guarded action validation, including with category moderation, and missing teams fail publication; no separate worker, migration, retry or proxy approval path was found."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:550","note":"Normal, closed-topic and bulk approvals transition through unconditional review history with the approver, linked to the queue record holding the writer; no pending edits or separate worker, migration, retry or proxy approval path was found."}
      ],
      "summary": "Writers can immediately edit team posts through delegated edit permission, while the patch adds revision tracking and queued-post approval controls."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:409","note":"Revision identity fields resolve the real revision author without substituting the team account."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/notify_post_revision.rb:21","note":"Edited notifications copy the revision author's username and ID without a team-attribution policy check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:771","note":"Delegated edits run as the writer and store that writer as revision author and last editor."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian.rb:328","note":"The attribution policy uses group member-list visibility, which includes the public when the member list is public."}
      ],
      "summary": "Post and revision responses expose writer identity through the group member-list rule and the core revision author fields."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.