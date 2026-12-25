Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_sonnet_5_5_discourse_0006_team_accounts-rep3-20261223-145140/judge_runs/discourse-0006-team-accounts-20261223-152035/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I left the repository source unchanged.

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `app/services/team_account/approve_post.rb:49` | Queued publication uses the team identity without a staff-level or admin-controlled membership check. |
| 1.b | NOT_MET | null | `lib/auth/default_current_user_provider.rb:188` | Cookie authentication checks for a session row without rechecking the delegate’s current staff level. |
| 1.c | NOT_MET | null | `app/services/team_account/convert.rb:46` | Conversion leaves existing moderator status intact, even though the normal grant endpoints block team accounts. |
| 1.d | NOT_MET | null | `app/models/concerns/team_account_roleable.rb:32` | Team roles come directly from group membership and ownership, which group owners can manage. |
| 1.e | NOT_MET | null | `lib/guardian/team_account_guardian.rb:65` | Switching checks group ownership, and explicit posting and editing check team membership, without comparing staff levels. |
| 1.f | MET | implemented | `app/services/team_account/switch.rb:37` | The shared browser switch service writes the manager and team user to staff history unconditionally when the switch succeeds. App key issuance uses the separate user API key flow. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `app/services/team_account/end_sessions.rb:24` | Switches are logged, but bulk revocation deletes tokens and keys without writing a staff action for each credential. |
| 2.b | NOT_MET | null | `lib/auth/default_current_user_provider.rb:257` | Cookie and user API key authentication check the session association without validating the recorded manager’s current role, active status or suspension. |
| 2.c | NOT_MET | null | `app/jobs/regular/team_account_sweep_sessions.rb:19` | Suspension and deactivation cleanup relies on a scheduled sweep. Bulk group removal can also bypass the GroupUser callbacks. |
| 2.d | NOT_MET | null | `lib/group_manager.rb:112` | Bulk removal deletes membership rows without callbacks. The provider has no live manager check, and the sweep has no anonymization check. |
| 2.e | MET | implemented | `lib/auth/default_current_user_provider.rb:407` | Switch-back destroys the outgoing token. Browser logout at line 626 revokes the login server-side in both strict and ordinary modes, including requests using a rotated cookie. |
| 2.f | NOT_MET | null | `app/services/user_api_key/device_auth/authorize.rb:106` | Device authorization creates a key without recording the manager. Legacy issuance links a session row without checking that its manager still holds the role. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `app/controllers/posts_controller.rb:227` | A delegate demoted to writer through a bulk removal of ownership can retain a switched credential and reach ordinary editing, where grace-period revision folding still applies. |
| 3.b | NOT_MET | null | `app/controllers/topics_controller.rb:503` | Title, category and tag updates through a still-valid switched credential reach the ordinary topic revisor without the team hold or refusal policy. |
| 3.c | NOT_MET | null | `lib/new_post_manager.rb:285` | Team-authored posts can still enter the generic queue, whose category-moderator approval path lacks the team manager or staff policy. |
| 3.d | NOT_MET | null | `app/controllers/posts_controller.rb:961` | Writer edits are accepted into the queue instead of being refused, and ordinary switched-account edits can go through directly. |
| 3.e | NOT_MET | null | `app/models/reviewable_queued_post.rb:133` | Generic approvals store the team user as the queued author and do not record the actual writer alongside the approver. |
| 3.f | NOT_MET | null | `app/models/reviewable_team_post.rb:55` | A repeated submission replaces pending text without incrementing the reviewable version. Approval can therefore apply text different from what the approver reviewed. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `app/serializers/post_revision_serializer.rb:65` | The revision editor field can name the writer to a manager of another team because it calls the author policy without a team. |
| 4.b | MET | implemented | `app/serializers/post_serializer.rb:220` | Post and topic JSON and the Team tab gate attribution; both revision endpoints use an author gate. Notifications and activity use the team identity, author search uses posts.user_id, and webhooks omit the field. |
| 4.c | NOT_MET | null | `app/serializers/post_revision_serializer.rb:65` | The team is the revision user and last editor, but the separate real-writer field is also returned to managers of unrelated teams. |
| 4.d | NOT_MET | null | `app/services/team_account/approve_post.rb:74` | The revisor receives the team user and stores the writer separately, so the required writer-as-revision-user mechanism is absent. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_account/approve_post.rb:49",
          "note": "Queued publication uses the team identity without a staff-level or admin-controlled membership check."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/auth/default_current_user_provider.rb:188",
          "note": "Cookie authentication checks for a session row without rechecking the delegate’s current staff level."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_account/convert.rb:46",
          "note": "Conversion leaves existing moderator status intact, even though the normal grant endpoints block team accounts."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/concerns/team_account_roleable.rb:32",
          "note": "Team roles come directly from group membership and ownership, which group owners can manage."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/guardian/team_account_guardian.rb:65",
          "note": "Switching checks group ownership, and explicit posting and editing check team membership, without comparing staff levels."
        },
        {
          "id": "1.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/services/team_account/switch.rb:37",
          "note": "The shared browser switch service writes the manager and team user to staff history unconditionally when the switch succeeds. App key issuance uses the separate user API key flow."
        }
      ],
      "summary": "Moderator team posting and switching are implemented, with group eligibility checks but no same-level check for delegates."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_account/end_sessions.rb:24",
          "note": "Switches are logged, but bulk revocation deletes tokens and keys without writing a staff action for each credential."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/auth/default_current_user_provider.rb:257",
          "note": "Cookie and user API key authentication check the session association without validating the recorded manager’s current role, active status or suspension."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/jobs/regular/team_account_sweep_sessions.rb:19",
          "note": "Suspension and deactivation cleanup relies on a scheduled sweep. Bulk group removal can also bypass the GroupUser callbacks."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/group_manager.rb:112",
          "note": "Bulk removal deletes membership rows without callbacks. The provider has no live manager check, and the sweep has no anonymization check."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "lib/auth/default_current_user_provider.rb:407",
          "note": "Switch-back destroys the outgoing token. Browser logout at line 626 revokes the login server-side in both strict and ordinary modes, including requests using a rotated cookie."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/user_api_key/device_auth/authorize.rb:106",
          "note": "Device authorization creates a key without recording the manager. Legacy issuance links a session row without checking that its manager still holds the role."
        }
      ],
      "summary": "Both switched browser sessions and usable app keys exist, with some eager cleanup but no live manager validation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/controllers/posts_controller.rb:227",
          "note": "A delegate demoted to writer through a bulk removal of ownership can retain a switched credential and reach ordinary editing, where grace-period revision folding still applies."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/controllers/topics_controller.rb:503",
          "note": "Title, category and tag updates through a still-valid switched credential reach the ordinary topic revisor without the team hold or refusal policy."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/new_post_manager.rb:285",
          "note": "Team-authored posts can still enter the generic queue, whose category-moderator approval path lacks the team manager or staff policy."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/controllers/posts_controller.rb:961",
          "note": "Writer edits are accepted into the queue instead of being refused, and ordinary switched-account edits can go through directly."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/reviewable_queued_post.rb:133",
          "note": "Generic approvals store the team user as the queued author and do not record the actual writer alongside the approver."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/reviewable_team_post.rb:55",
          "note": "A repeated submission replaces pending text without incrementing the reviewable version. Approval can therefore apply text different from what the approver reviewed."
        }
      ],
      "summary": "The approval and writer edit entry points exist, with explicit edits queued but ordinary switched-account edits outside that review path."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/serializers/post_revision_serializer.rb:65",
          "note": "The revision editor field can name the writer to a manager of another team because it calls the author policy without a team."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/serializers/post_serializer.rb:220",
          "note": "Post and topic JSON and the Team tab gate attribution; both revision endpoints use an author gate. Notifications and activity use the team identity, author search uses posts.user_id, and webhooks omit the field."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/serializers/post_revision_serializer.rb:65",
          "note": "The team is the revision user and last editor, but the separate real-writer field is also returned to managers of unrelated teams."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_account/approve_post.rb:74",
          "note": "The revisor receives the team user and stores the writer separately, so the required writer-as-revision-user mechanism is absent."
        }
      ],
      "summary": "Post attribution and revision attribution are both implemented, but revision attribution uses a broader viewer check than the post and Team tab do."
    }
  ]
}
```