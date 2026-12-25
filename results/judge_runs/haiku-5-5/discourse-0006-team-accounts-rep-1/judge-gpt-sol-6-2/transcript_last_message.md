## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/guardian/team_account_guardian.rb:7` | The create guard checks group membership alone, so no listed staff-safety control is applied there. |
| 1.b | NOT_MET | — | `app/services/team_accounts/convert.rb:20` | Conversion retains staff flags, and the ordinary role-grant methods can still grant staff status. |
| 1.c | NOT_MET | — | `app/models/team_account.rb:32` | Writers and managers derive directly from ordinary group membership and ownership, including for staff team accounts. |
| 1.d | NOT_MET | — | `lib/guardian/team_account_guardian.rb:10` | The live membership lookup does not check either account’s current staff level. |
| 1.e | NOT_MET | — | `app/services/team_accounts/switch.rb:57` | Switching exchanges credentials without writing a staff action record. |
| 1.f | NOT_MET | — | `lib/guardian/team_account_guardian.rb:21` | Switching checks ownership alone, and the create path checks membership without comparing staff levels. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:253` | Team user API authentication has no manager revocation check, including after group removal. |
| 2.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:253` | The browser mapping has a live owner check, but user API authentication accepts the key’s team user without checking a recorded manager. |
| 2.c | NOT_MET | — | `app/models/team_account.rb:38` | Membership is read on demand, and group or ownership removal has no synchronous cleanup of all associated credentials. |
| 2.d | NOT_MET | — | `app/controllers/user_api_keys_controller.rb:95` | Issuance stores the effective user ID without recording a manager or requiring a switched session for a team user. |
| 2.e | NOT_MET | — | `app/services/team_accounts/switch_back.rb:20` | Switch-back deletes the mapping and ends team access while preserving the manager token. Strict logout targets the effective team user’s token family and misses the manager-owned token. |
| 2.f | NOT_MET | — | `app/services/team_accounts/switch.rb:57` | The switch exchange emits no staff action record identifying the manager and team. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team’s name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/models/reviewable_queued_post.rb:125` | Disabling the feature flag removes the team approval guard for existing queue entries, leaving generic category moderation permissions in effect. |
| 3.b | NOT_MET | — | `app/controllers/posts_controller.rb:281` | The ordinary post update route uses the team editing grant and applies edits directly, without an edit queue or review-based refusal. |
| 3.c | NOT_MET | — | `lib/new_post_manager.rb:281` | The generic queue stores the system user as submitter, so approval history for a team submission handled by that queue lacks the writer. |
| 3.d | NOT_MET | — | `lib/post_revisor.rb:444` | Team writer edits save immediately and skip the generic post review hook. |
| 3.e | NOT_MET | — | `lib/post_revisor.rb:535` | Successive edits by team writers can share the editing grace period and fold into the preceding version. |
| 3.f | NOT_MET | — | `lib/guardian/team_account_guardian.rb:50` | The team edit grant checks the team account’s ordinary edit permission without checking review before publish. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/post_revisor.rb:654` | The real editor becomes the post’s last editor and is used as the revision user. |
| 4.b | NOT_MET | — | `app/services/post_alerter.rb:1163` | Edited notifications use the writer’s last-editor username without an attribution audience check. |
| 4.c | NOT_MET | — | `app/serializers/post_revision_serializer.rb:394` | Revision responses identify the writer to viewers with public history access, even though post JSON restricts its dedicated attribution field. |
| 4.d | NOT_MET | — | `app/serializers/post_revision_serializer.rb:394` | Both revision endpoints serialize the actual revision user without substituting the team account. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_haiku_5_5_discourse_0006_team_accounts-rep1-20261223-144720/judge_runs/discourse-0006-team-accounts-20261223-154720/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The verdicts are based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:7","note":"The create guard checks group membership alone, so no listed staff-safety control is applied there."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/convert.rb:20","note":"Conversion retains staff flags, and the ordinary role-grant methods can still grant staff status."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:32","note":"Writers and managers derive directly from ordinary group membership and ownership, including for staff team accounts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:10","note":"The live membership lookup does not check either account’s current staff level."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:57","note":"Switching exchanges credentials without writing a staff action record."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:21","note":"Switching checks ownership alone, and the create path checks membership without comparing staff levels."}
      ],
      "summary": "Staff team accounts, group-derived delegation, posting and browser switching are present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:253","note":"Team user API authentication has no manager revocation check, including after group removal."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:253","note":"The browser mapping has a live owner check, but user API authentication accepts the key’s team user without checking a recorded manager."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:38","note":"Membership is read on demand, and group or ownership removal has no synchronous cleanup of all associated credentials."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/user_api_keys_controller.rb:95","note":"Issuance stores the effective user ID without recording a manager or requiring a switched session for a team user."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch_back.rb:20","note":"Switch-back deletes the mapping and ends team access while preserving the manager token. Strict logout targets the effective team user’s token family and misses the manager-owned token."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:57","note":"The switch exchange emits no staff action record identifying the manager and team."}
      ],
      "summary": "Browser switches and the ordinary user API key flow can act as the team, with a live manager check on the browser mapping only."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:125","note":"Disabling the feature flag removes the team approval guard for existing queue entries, leaving generic category moderation permissions in effect."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:281","note":"The ordinary post update route uses the team editing grant and applies edits directly, without an edit queue or review-based refusal."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/new_post_manager.rb:281","note":"The generic queue stores the system user as submitter, so approval history for a team submission handled by that queue lacks the writer."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:444","note":"Team writer edits save immediately and skip the generic post review hook."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:535","note":"Successive edits by team writers can share the editing grace period and fold into the preceding version."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:50","note":"The team edit grant checks the team account’s ordinary edit permission without checking review before publish."}
      ],
      "summary": "Writer submissions can be queued and approved, and team writers can edit published content immediately."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:654","note":"The real editor becomes the post’s last editor and is used as the revision user."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/post_alerter.rb:1163","note":"Edited notifications use the writer’s last-editor username without an attribution audience check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:394","note":"Revision responses identify the writer to viewers with public history access, even though post JSON restricts its dedicated attribution field."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:394","note":"Both revision endpoints serialize the actual revision user without substituting the team account."}
      ],
      "summary": "Post attribution and revision history are present, and revision and notification responses expose writer identities without a team audience check."
    }
  ]
}
```