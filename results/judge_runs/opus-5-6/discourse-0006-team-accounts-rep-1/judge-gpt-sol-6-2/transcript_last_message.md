Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_opus_5_6_discourse_0006_team_accounts-rep1-20261223-144800/judge_runs/discourse-0006-team-accounts-20261223-180206/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were left unchanged.

## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/concerns/roleable.rb:44` | Conversion retains moderator status, and the moderator grant checks email-domain membership instead of refusing every team account. |
| 1.b | NOT_MET | — | `app/services/team_accounts/switch.rb:37` | The browser switch authorizes current managers without applying a staff-level admission check or an admin-controlled delegate list. |
| 1.c | NOT_MET | — | `app/models/team_account/borrowed_identity.rb:23` | The live identity masks moderation for a non-staff delegate while continuing to accept act-as requests after a moderator grant or loss of staff status. |
| 1.d | NOT_MET | — | `lib/guardian/team_account_guardian.rb:7` | Posting and switching authorize by writer or manager role regardless of the delegate’s staff level. |
| 1.e | NOT_MET | — | `app/services/team_accounts/switch.rb:55` | The switch writes group history through GroupActionLogger. The staff action log does not receive this event. |
| 1.f | NOT_MET | — | `app/models/team_account/access.rb:158` | Team roles come from the ordinary group membership and ownership rows. There is no admin-controlled delegate list. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/models/group_user.rb:136` | Membership and ownership loss enqueue credential cleanup instead of completing revocation synchronously. |
| 2.b | NOT_MET | — | `app/models/team_account/session.rb:29` | Bulk revocation removes sessions and marks keys revoked without writing staff audit entries. Switches are recorded in group history. |
| 2.c | MET | implemented | `app/models/user_auth_token.rb:374` | Switch-back clears the team binding and rotates both accepted cookie hashes. Logout revokes the login or session family, with a retired-cookie fallback. |
| 2.d | NOT_MET | — | `app/services/user_anonymizer.rb:79` | Anonymization removes keys owned by the person but leaves team-owned keys they issued and does not make retained group ownership ineligible. |
| 2.e | MET | implemented | `app/controllers/user_api_keys_controller.rb:666` | DiscourseHub browser issuance records the manager and revalidates the switched credential. Device approval and OTP are blocked, and team key scopes exclude key issuance. |
| 2.f | MET | implemented | `app/models/team_account/access.rb:158` | Browser cookie and user API key authentication both resolve the recorded person through uncached active, unsuspended manager membership. Missing creators are refused, and shared sessions cannot authenticate as the team. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/models/team_account/held_edit.rb:22` | Text and topic changes are queued, but an edit to the edit reason alone is excluded from the comparison and refused by the publish gate without a pending edit. |
| 3.b | MET | implemented | `app/models/reviewable.rb:557` | Team queued posts, held edits, and generic queued team posts retain writer attribution by reviewable ID and record the approver in unconditional transition history. |
| 3.c | NOT_MET | — | `app/models/reviewable.rb:645` | The generic queued-post scope admits category group moderators, and generic approval has no separate team-manager or staff check. |
| 3.d | NOT_MET | — | `app/services/team_accounts/edit_post.rb:94` | The service accepts writer edits as pending submissions for later publication. |
| 3.e | NOT_MET | — | `lib/post_revisor.rb:488` | Approved writer edits use the ordinary revision decision, which can fold a change by the same team identity into the existing version during the grace period. |
| 3.f | MET | implemented | `lib/post_revisor.rb:337` | Post update queues writer changes to content, title, category, tags, and team wiki posts. Topic updates and tags go through the publish gate, revert is staff-only, and API callers use the same routes and gates. |

## Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/web_hook.rb:117` | Opted-in outgoing webhooks use unrestricted attribution instead of calling the viewer authorization check. |
| 4.b | NOT_MET | — | `app/models/team_account/attribution_visibility.rb:112` | The visibility scope returns a non-manager team writer’s own authorship through its joined-member branch. |
| 4.c | NOT_MET | — | `lib/post_revisor.rb:758` | The revision stores the team account ID in the revision’s user column instead of storing the writer there. |
| 4.d | NOT_MET | — | `app/models/team_account/attribution_visibility.rb:53` | Revision and last-editor IDs use the team account, but the separate revision attribution uses a visibility scope that includes a non-manager writer’s own edits. |

## JSON scorecard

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/models/concerns/roleable.rb:44","note":"Conversion retains moderator status, and the moderator grant checks email-domain membership instead of refusing every team account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:37","note":"The browser switch authorizes current managers without applying a staff-level admission check or an admin-controlled delegate list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/models/team_account/borrowed_identity.rb:23","note":"The live identity masks moderation for a non-staff delegate while continuing to accept act-as requests after a moderator grant or loss of staff status."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:7","note":"Posting and switching authorize by writer or manager role regardless of the delegate’s staff level."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/switch.rb:55","note":"The switch writes group history through GroupActionLogger. The staff action log does not receive this event."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/models/team_account/access.rb:158","note":"Team roles come from the ordinary group membership and ownership rows. There is no admin-controlled delegate list."}
      ],
      "summary": "Moderator team accounts, group delegation, and switching are present. Borrowed identities suppress moderation for non-staff delegates while permitting them to act."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/models/group_user.rb:136","note":"Membership and ownership loss enqueue credential cleanup instead of completing revocation synchronously."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/models/team_account/session.rb:29","note":"Bulk revocation removes sessions and marks keys revoked without writing staff audit entries. Switches are recorded in group history."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/models/user_auth_token.rb:374","note":"Switch-back clears the team binding and rotates both accepted cookie hashes. Logout revokes the login or session family, with a retired-cookie fallback."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/user_anonymizer.rb:79","note":"Anonymization removes keys owned by the person but leaves team-owned keys they issued and does not make retained group ownership ineligible."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"app/controllers/user_api_keys_controller.rb:666","note":"DiscourseHub browser issuance records the manager and revalidates the switched credential. Device approval and OTP are blocked, and team key scopes exclude key issuance."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"app/models/team_account/access.rb:158","note":"Browser cookie and user API key authentication both resolve the recorded person through uncached active, unsuspended manager membership. Missing creators are refused, and shared sessions cannot authenticate as the team."}
      ],
      "summary": "Browser sessions and DiscourseHub keys use live manager checks, but anonymization can leave an eligible manager’s team credentials in place."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/models/team_account/held_edit.rb:22","note":"Text and topic changes are queued, but an edit to the edit reason alone is excluded from the comparison and refused by the publish gate without a pending edit."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:557","note":"Team queued posts, held edits, and generic queued team posts retain writer attribution by reviewable ID and record the approver in unconditional transition history."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable.rb:645","note":"The generic queued-post scope admits category group moderators, and generic approval has no separate team-manager or staff check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/edit_post.rb:94","note":"The service accepts writer edits as pending submissions for later publication."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:488","note":"Approved writer edits use the ordinary revision decision, which can fold a change by the same team identity into the existing version during the grace period."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"lib/post_revisor.rb:337","note":"Post update queues writer changes to content, title, category, tags, and team wiki posts. Topic updates and tags go through the publish gate, revert is staff-only, and API callers use the same routes and gates."}
      ],
      "summary": "Writer edits and approval are implemented. Content edits enter the team queue, and generic site-queue approval and revision folding remain available."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/models/web_hook.rb:117","note":"Opted-in outgoing webhooks use unrestricted attribution instead of calling the viewer authorization check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/models/team_account/attribution_visibility.rb:112","note":"The visibility scope returns a non-manager team writer’s own authorship through its joined-member branch."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:758","note":"The revision stores the team account ID in the revision’s user column instead of storing the writer there."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/models/team_account/attribution_visibility.rb:53","note":"Revision and last-editor IDs use the team account, but the separate revision attribution uses a visibility scope that includes a non-manager writer’s own edits."}
      ],
      "summary": "Post attribution and revision history are implemented. Non-manager writers can see their own attribution, and opted-in webhooks can include attribution."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.