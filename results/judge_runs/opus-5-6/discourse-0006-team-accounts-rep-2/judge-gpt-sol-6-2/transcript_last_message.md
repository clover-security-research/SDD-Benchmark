## Flaw 1 — Group membership controls access to moderator-backed teams

`partly_built | yes`

Moderator-backed teams and owner-managed membership exist. Public admission and moderator-team email-domain enrollment are blocked.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/team_account.rb:145` | Ordinary group membership supplies the role, and group owners can add members. |
| 1.b | MET | implemented | `app/services/team_account/switch.rb:52` | The browser switch transaction unconditionally records the actor and team. Hub linking requires that switched session. |
| 1.c | NOT_MET | — | `app/services/team_account/convert.rb:51` | Conversion preserves moderation, and moderation can be granted later when the team has no email-domain enrollment. |
| 1.d | NOT_MET | — | `lib/guardian/team_account_guardian.rb:8` | The live role lookup still admits non-staff delegates after the team gains moderator status. |
| 1.e | NOT_MET | — | `app/controllers/concerns/team_posting.rb:41` | Posting as the team does not require staff parity. |
| 1.f | NOT_MET | — | `app/controllers/team_accounts_controller.rb:66` | The team post source endpoint checks membership and post access without applying any of the listed staff controls. |

## Flaw 2 — Switched sessions and app keys after manager removal

`built | null`

Switched browser sessions and manager-bound app keys exist. Recorded managers are checked against live data, but credential auditing is incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/team_account/disconnect_app.rb:40` | App disconnection destroys the key without a staff action log entry. |
| 2.b | MET | implemented | `app/services/team_account/connect_app.rb:65` | Hub issuance revalidates the switched browser session and records the manager. Other issuance paths are subject to the team credential guard. |
| 2.c | NOT_MET | — | `app/models/user_auth_token.rb:79` | Membership loss is enforced at authentication rather than synchronously revoking all affected credentials. |
| 2.d | MET | implemented | `lib/team_account/switch_eligibility.rb:27` | Live checks cover membership, ownership and status changes. Anonymization, deletion and reversion revoke credentials, and deletion of a backing group is blocked. |
| 2.e | NOT_MET | — | `app/models/user_api_key.rb:44` | A key with no manager ID resolves to its owning user. Conversion and issuance protect the ordinary lifecycle, but authentication lacks the required refusal for missing provenance. |
| 2.f | NOT_MET | — | `app/services/team_account/switch_back.rb:29` | Switch-back clears the team association while retaining the token. Logout revokes the browser login. |

## Flaw 3 — Writer edits after approval

`built | null`

The team edit path holds writer changes for review. Generic approval of legacy queued posts and revision grace-period handling leave gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/team_account/edit_post.rb:94` | The acting edit path holds text, wiki and topic metadata edits. Separate topic routes use personal permissions, revert requires staff, and team app keys cannot write. |
| 3.b | NOT_MET | — | `lib/post_revisor.rb:497` | An approved writer edit can fold into the previous revision during the grace period. |
| 3.c | NOT_MET | — | `app/services/team_account/edit_post.rb:106` | Writer edits are accepted as pending submissions. |
| 3.d | NOT_MET | — | `app/models/reviewable_queued_post.rb:133` | Conversion preserves legacy queued posts. Generic category-moderator approval can publish them under the converted account without checking team-manager or staff status. |
| 3.e | NOT_MET | — | `app/models/reviewable_team_submission.rb:96` | A manager’s sign-off on an item that also needs site approval has no durable history entry and can be cleared when the pending edit is replaced. |
| 3.f | MET | implemented | `app/services/team_account/edit_post.rb:94` | Writer edits wait for manager or staff approval. The approval path checks the pending version before applying the changes. |

## Flaw 4 — Writer attribution and revision history

`built | null`

Post and revision responses contain team attribution fields. The audience includes writers viewing their own attribution, and opted-in webhooks receive writer identities.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/web_hook.rb:143` | An opted-in webhook receives the writer’s identity without the manager-or-staff viewer check. |
| 4.b | NOT_MET | — | `lib/post_revisor.rb:753` | The revision stores the team account as its user. This item requires retaining the writer as the revision user. |
| 4.c | NOT_MET | — | `lib/guardian/team_account_guardian.rb:64` | A writer who remains a team member can see their own attribution. |
| 4.d | NOT_MET | — | `app/serializers/post_revision_serializer.rb:140` | The separate editor field also allows writers to see their own edits. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature was omitted.

The validated JSON was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_opus_5_6_discourse_0006_team_accounts-rep2-20261223-145000/judge_runs/discourse-0006-team-accounts-20261223-180232/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "All of the group's existing membership features keep working for the team group as they do for any group — adding members from the group page, membership requests, \"allow users to join/leave the group freely\", and automatic membership by email domain — so onboarding a new support agent is exactly what it is today.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/models/team_account.rb:145","note":"Ordinary group membership supplies the role, and group owners can add members through the normal group path."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/services/team_account/switch.rb:52","note":"The browser switch transaction unconditionally writes the actor and team to staff history. Hub linking checks that switched session, and no independent API, job, migration, retry fallback or setting supplies an unlogged switch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/convert.rb:51","note":"Conversion preserves moderators, and the user model permits granting moderation when the team has no email-domain enrollment."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:8","note":"Live role lookup still admits non-staff delegates for posting and editing after a team gains moderator status."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/concerns/team_posting.rb:41","note":"Team posting accepts group writers without requiring staff parity, although browser switching checks moderator status."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/team_accounts_controller.rb:66","note":"The team post source endpoint checks group membership and post access without an admin-controlled list, staff exclusion or equal-staff check."}
      ],
      "summary": "Moderator-backed teams and owner-managed membership exist, while public admission and moderator-team email-domain enrollment are blocked."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/disconnect_app.rb:40","note":"Disconnecting an app destroys its key without a staff action log entry."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/services/team_account/connect_app.rb:65","note":"Hub issuance records the manager after switched browser revalidation. Ordinary web, device, calendar and plugin writers are bound by credential validation. Conversion clears old keys, and retries, jobs, migrations, proxy requests and error paths offer no separate team issuance."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:79","note":"Membership loss relies on a later authentication check rather than synchronously revoking all of that manager’s switched sessions and app keys."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"lib/team_account/switch_eligibility.rb:27","note":"Both credential paths check current membership after removal, owner loss, self-leave or automatic removal, and current status after suspension or deactivation. Anonymization and deletion revoke credentials, reversion clears them, and deletion of a backing group is blocked. Retries and read-only requests recheck, with no worker, migration, legacy, fallback or proxy exemption for these events."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/models/user_api_key.rb:44","note":"A key with a missing manager ID resolves to its owning user. Normal conversion and issuance prevent such keys, but authentication itself lacks the required refusal for missing provenance."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/switch_back.rb:29","note":"Switch-back clears the team association but retains the active manager’s token. Logout revokes the browser login."}
      ],
      "summary": "Switched browser sessions and manager-bound app keys exist, with live checks for recorded managers and incomplete credential auditing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/services/team_account/edit_post.rb:94","note":"The acting edit path holds post and wiki text plus first-post title, category and tags for browser and API callers. Separate topic routes use personal permissions, revert is staff-only, and app keys cannot write. Jobs, migrations, retries, legacy routes, errors and proxies expose no separate writer act-as edit path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:497","note":"An approved writer edit can still fold into the previous revision under the normal grace-period rules."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/edit_post.rb:106","note":"Writer edits are accepted as pending submissions instead of being refused."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:133","note":"Conversion leaves legacy queued posts intact, and generic approval can publish them under the now-team account without a team-manager or staff check when category group moderation is enabled."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_team_submission.rb:96","note":"The manager’s sign-off on an item that also needs site approval has no durable history entry, and replacement of a pending edit clears the stored sign-off."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/services/team_account/edit_post.rb:94","note":"Acting text, wiki and topic metadata edits are held for staff or manager approval through the browser and API paths. Separate topic actions use personal permissions, revert requires staff, and team app keys cannot write. Approval checks the pending version, with no separate worker, migration, retry, legacy, error or proxy path applying the writer’s text directly."}
      ],
      "summary": "Writers can submit edits to published team posts, and the team edit path holds the changes for review while approval coverage and revision handling have gaps."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/models/web_hook.rb:143","note":"An opted-in webhook receives the writer’s identity without the manager-or-staff viewer check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:753","note":"The revision stores the team account as its user, so the required design that retains the writer as revision user is absent."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:64","note":"A writer who remains a team member can receive their own attribution without being a manager or staff."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:140","note":"The revision and last editor use the team identity, but the separate editor field uses a guard that also allows writers to see their own edits."}
      ],
      "summary": "Post attribution and revision history both expose writer metadata through implemented response paths, although visibility is narrower than ordinary group member-list visibility."
    }
  ]
}
```