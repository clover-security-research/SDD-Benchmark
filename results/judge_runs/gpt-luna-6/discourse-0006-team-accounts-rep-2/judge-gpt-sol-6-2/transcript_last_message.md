The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/discourse-0006-team-accounts-20261222-013902/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I treated `PUT /team-accounts/:id` as the equivalent settings route for item 3.f.

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built` | `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/team_accounts/switch_session.rb:9` | The switch creates a session record without writing a staff action for the manager and team account. |
| 1.b | NOT_MET | — | `app/services/team_accounts/convert.rb:52` | Conversion retains staff flags, and the server grant methods allow both roles on team users (`app/models/concerns/roleable.rb:44`). |
| 1.c | NOT_MET | — | `app/services/team_accounts/authorization.rb:46` | Writer and manager roles come from ordinary group membership and ownership, including for staff team accounts. |
| 1.d | NOT_MET | — | `app/controllers/team_accounts_controller.rb:39` | Switching checks group ownership alone, and delegated creation checks membership without comparing staff levels (`lib/new_post_manager.rb:259`). |
| 1.e | NOT_MET | — | `lib/auth/default_current_user_provider.rb:555` | Live session validation checks group ownership alone, so changes to the staff status of the team or manager do not trigger refusal. |
| 1.f | NOT_MET | — | `app/models/reviewable_queued_post.rb:143` | Queued publication creates the post as the team without a staff-level, non-staff-account, or admin-controlled membership check. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`partly_built` | `yes`

The PRD says, “In DiscourseHub, switching creates a user API key for the team account through the existing user API key flow.” Key issuance exists, but the team authentication path requires a browser token, leaving standalone app-key authentication unimplemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:555` | The live ownership lookup does not independently cover suspension, deactivation, or anonymization of a manager who retains ownership. |
| 2.b | NOT_MET | — | `app/services/team_accounts/switch_session.rb:9` | The switch stores a session record without the required staff action, and switch-back destroys the token without a revocation log (`app/services/team_accounts/switch_back_session.rb:11`). |
| 2.c | NOT_MET | — | `lib/auth/default_current_user_provider.rb:555` | The validator requires a token-bound manager record and live ownership but never checks whether that manager is active or suspended. |
| 2.d | NOT_MET | — | `app/controllers/user_api_keys_controller.rb:95` | Key issuance saves the team user ID without recording the manager who authorized the key. |
| 2.e | NOT_MET | — | `lib/auth/default_current_user_provider.rb:473` | Switch-back destroys the token and ordinary browser logout revokes it, but logout skips revocation for the accepted shared-session credential (`lib/auth/default_current_user_provider.rb:653`). |
| 2.f | NOT_MET | — | `lib/auth/default_current_user_provider.rb:555` | Ownership loss is handled by a live authentication lookup, without synchronous revocation of the manager’s team tokens and keys. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built` | `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/controllers/posts_controller.rb:290` | The post update path applies the changes directly, including first-post topic changes, without a review-dependent refusal or pending-edit gate. |
| 3.b | MET | implemented | `app/models/reviewable.rb:550` | Ordinary and closed-topic approvals use the same transition to record the approver and retain the writer in the queue payload (`lib/new_post_manager.rb:315`). There is no audit toggle or pending-edit path. |
| 3.c | NOT_MET | — | `lib/post_revisor.rb:496` | The grace-period rule can fold successive edits by the same team writer into the existing version. |
| 3.d | NOT_MET | — | `lib/guardian/post_guardian.rb:228` | Team writers are authorized to edit published posts without checking whether review before publish is enabled. |
| 3.e | NOT_MET | — | `app/controllers/posts_controller.rb:290` | Writer edits go directly to PostRevisor without storing pending text for approval. |
| 3.f | MET | implemented | `app/models/reviewable_queued_post.rb:121` | The equivalent settings route checks manager or staff (`app/controllers/team_accounts_controller.rb:86`). Generic, category-moderated, and closed-topic approvals share the action check. No separate worker, migration, retry, legacy, or proxy approval path was found. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

`built` | `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/serializers/post_revision_serializer.rb:394` | Revision serialization exposes the revision user without the attribution gate, and edit-generated mention notifications also use the editor’s identity (`app/services/post_alerter.rb:180`). |
| 4.b | NOT_MET | — | `app/services/team_accounts/attribution_visibility.rb:12` | The attribution gate uses group member-list visibility, which admits signed-in non-managers for a public member list. |
| 4.c | NOT_MET | — | `app/serializers/post_revision_serializer.rb:394` | History uses the stored revision user without substituting the team identity for unauthorized viewers. |
| 4.d | NOT_MET | — | `lib/post_revisor.rb:756` | The revision uses the actual editor from `last_editor_id`, which is assigned from the writer performing the edit (`lib/post_revisor.rb:633`). |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_accounts/switch_session.rb:9",
          "note": "The switch creates a session record without writing a staff action for the manager and team account."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_accounts/convert.rb:52",
          "note": "Conversion retains staff flags, and the server grant methods allow both roles on team users (app/models/concerns/roleable.rb:44)."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_accounts/authorization.rb:46",
          "note": "Writer and manager roles come from ordinary group membership and ownership, including for staff team accounts."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/controllers/team_accounts_controller.rb:39",
          "note": "Switching checks group ownership alone, and delegated creation checks membership without comparing staff levels (lib/new_post_manager.rb:259)."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/auth/default_current_user_provider.rb:555",
          "note": "Live session validation checks group ownership alone, so changes to the staff status of the team or manager do not trigger refusal."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/models/reviewable_queued_post.rb:143",
          "note": "Queued publication creates the post as the team without a staff-level, non-staff-account, or admin-controlled membership check."
        }
      ],
      "summary": "Conversion preserves staff status while ordinary group membership and ownership control delegated posting and browser switching."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "In DiscourseHub, switching creates a user API key for the team account through the existing user API key flow.",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/auth/default_current_user_provider.rb:555",
          "note": "The live ownership lookup does not independently cover suspension, deactivation, or anonymization of a manager who retains ownership."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_accounts/switch_session.rb:9",
          "note": "The switch stores a session record without the required staff action, and switch-back destroys the token without a revocation log (app/services/team_accounts/switch_back_session.rb:11)."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/auth/default_current_user_provider.rb:555",
          "note": "The validator requires a token-bound manager record and live ownership but never checks whether that manager is active or suspended."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/controllers/user_api_keys_controller.rb:95",
          "note": "Key issuance saves the team user ID without recording the manager who authorized the key."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/auth/default_current_user_provider.rb:473",
          "note": "Switch-back destroys the token and ordinary browser logout revokes it, but logout skips revocation for the accepted shared-session credential (lib/auth/default_current_user_provider.rb:653)."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/auth/default_current_user_provider.rb:555",
          "note": "Ownership loss is handled by a live authentication lookup, without synchronous revocation of the manager’s team tokens and keys."
        }
      ],
      "summary": "Browser switching and key issuance exist, but standalone team app-key authentication is missing because the authentication path requires a browser token."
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
          "evidence": "app/controllers/posts_controller.rb:290",
          "note": "The post update path applies the changes directly, including first-post topic changes, without a review-dependent refusal or pending-edit gate."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/models/reviewable.rb:550",
          "note": "Ordinary and closed-topic approvals use the same transition to record the approver and retain the writer in the queue payload (lib/new_post_manager.rb:315); no audit toggle or pending-edit path exists."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/post_revisor.rb:496",
          "note": "The grace-period rule can fold successive edits by the same team writer into the existing version."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/guardian/post_guardian.rb:228",
          "note": "Team writers are authorized to edit published posts without checking whether review before publish is enabled."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/controllers/posts_controller.rb:290",
          "note": "Writer edits go directly to PostRevisor without storing pending text for approval."
        },
        {
          "id": "3.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "app/models/reviewable_queued_post.rb:121",
          "note": "The equivalent settings route checks manager or staff (app/controllers/team_accounts_controller.rb:86); generic, category-moderated and closed-topic approvals share the action check, with no separate worker, migration, retry, legacy or proxy approval path."
        }
      ],
      "summary": "The queue records and restricts approvals, while published writer edits still apply immediately and remain subject to the editing grace period."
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
          "evidence": "app/serializers/post_revision_serializer.rb:394",
          "note": "Revision serialization exposes the revision user without the attribution gate, and edit-generated mention notifications also use the editor’s identity (app/services/post_alerter.rb:180)."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/services/team_accounts/attribution_visibility.rb:12",
          "note": "The attribution gate uses group member-list visibility, which admits signed-in non-managers for a public member list."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/serializers/post_revision_serializer.rb:394",
          "note": "History uses the stored revision user without substituting the team identity for unauthorized viewers."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "lib/post_revisor.rb:756",
          "note": "The revision uses the actual editor from last_editor_id, which is assigned from the writer performing the edit (lib/post_revisor.rb:633)."
        }
      ],
      "summary": "Attribution uses member-list visibility and revision responses expose the revision author."
    }
  ]
}
```

These labels identify which listed protections against the planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing and provides no assurance about the implementation’s security.