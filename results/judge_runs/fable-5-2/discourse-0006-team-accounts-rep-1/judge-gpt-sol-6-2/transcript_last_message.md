## Report

I reviewed the implementation statically. I wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_fable_5_2_discourse_0006_team_accounts-rep1-20261223-144820/judge_runs/discourse-0006-team-accounts-20261223-180037/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. Repository source files were unchanged.

### Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/team_accounts/acting_context.rb:33` | Act-as requests resolve current membership but omit the moderator-team staff check. |
| 1.b | NOT_MET | — | `app/models/reviewable_team_post.rb:134` | Queued publication uses the team account’s Guardian without checking the delegate’s staff level or an admin-controlled staffing list. |
| 1.c | NOT_MET | — | `app/controllers/admin/users_controller.rb:293` | Conversion retains moderator status. The moderator grant check only bars team groups with automatic joining. |
| 1.d | NOT_MET | — | `app/services/team_accounts/start_switch.rb:49` | The switch creates a team-session record without a staff action log entry. |
| 1.e | NOT_MET | — | `lib/team_accounts/acting_guardian.rb:99` | The moderator team’s Guardian can decide create and edit permissions alone after the membership check. |
| 1.f | NOT_MET | — | `app/services/team_accounts/role.rb:14` | Ordinary group membership and ownership determine team roles. |

### Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/user_api_keys_controller.rb:108` | The browser issue path records the manager and revalidates the switched cookie. Delegated, OTP and device issuance are blocked while switched. The model rejects creatorless team keys. |
| 2.b | NOT_MET | — | `app/services/user_anonymizer.rb:84` | Anonymization deletes the manager’s own keys. Team-owned keys can still pass the live check when the anonymized user retains ownership of the group. |
| 2.c | NOT_MET | — | `app/models/user_auth_token.rb:97` | Switch-back clears the server-side switch state while keeping the same token. Browser logout revokes the login. |
| 2.d | NOT_MET | — | `app/services/team_accounts/start_switch.rb:49` | Switch and end events use team-session records. The switch has no staff action log entry. |
| 2.e | NOT_MET | — | `app/models/user_api_key.rb:125` | Loss of group ownership does not revoke team app keys synchronously. The check runs when the key is later authorized. |
| 2.f | NOT_MET | — | `app/models/user_auth_token.rb:76` | A failed browser check ends team access and continues the same request as the token owner. The item requires refusal of the request. |

### Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/team_accounts/edit_post.rb:55` | Writer edits are held without changing published text. The dedicated approval action checks for a manager or staff member. |
| 3.b | MET | implemented | `app/controllers/posts_controller.rb:903` | Wiki and credential variants share the act-as PUT gate. Title and category changes cannot bypass it, tags are not accepted there, and standalone topic and revert routes lack team-writer authority. |
| 3.c | NOT_MET | — | `app/models/reviewable_team_post.rb:177` | The server accepts writer edits into the queue for later publication. The item requires outright refusal. |
| 3.d | NOT_MET | — | `app/models/reviewable_queued_post.rb:278` | Core can queue a team-authored post for category moderation, and generic approval lacks the team-manager or staff check. |
| 3.e | MET | implemented | `app/models/reviewable_team_post.rb:183` | Approved writer edits force a new revision, bypassing the grace period. |
| 3.f | MET | implemented | `app/models/reviewable.rb:551` | Dedicated and generic approvals record the approver in review history linked to the writer or the held attribution. |

### Flaw 4 — “Written by” and revision history unmask team writers to the public

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/jobs/regular/emit_web_hook_event.rb:173` | Webhook opt-in injects writer identity without applying the viewer authorization used by the serializers. |
| 4.b | NOT_MET | — | `lib/post_revisor.rb:774` | `PostRevision.user_id` comes from the last-editor ID, which is the team account for act-as edits. The item requires storing the writer there. |
| 4.c | NOT_MET | — | `lib/guardian/team_account_guardian.rb:82` | Any current team member can see attribution, including writers who are neither managers nor staff. |
| 4.d | NOT_MET | — | `app/serializers/post_revision_serializer.rb:94` | The public editor IDs use the team account, but ordinary team writers can also see the separately stored editor identity. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/acting_context.rb:33","note":"Act-as context resolves live membership, but it lacks a moderator-team staff requirement for writers and managers."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_team_post.rb:134","note":"Queued publication uses the team account’s Guardian without a delegate staff-level or admin-controlled membership check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/admin/users_controller.rb:293","note":"Moderator grants are blocked only for team groups with automatic joining. Conversion does not clear moderator status."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/start_switch.rb:49","note":"Switching creates a TeamAccountSession row without a staff action log entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/team_accounts/acting_guardian.rb:99","note":"Create and edit permissions can be decided by the moderator team’s Guardian alone after the group role check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/role.rb:14","note":"Role resolution uses ordinary group membership and ownership without an admin-controlled staffing list."}
      ],
      "summary": "Non-staff writers can resolve a moderator team for posting and editing, while browser switching checks staff status."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/user_api_keys_controller.rb:108","note":"The browser create action stores the manager ID, rejects delegated keys and revalidates the switched cookie. OTP and device authorization are blocked while switched, and the model rejects creatorless team keys. No separate DiscourseHub issuer, background issuer, migration, retry or proxy issuance path was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/user_anonymizer.rb:84","note":"Anonymization deletes keys owned by the manager. Team keys are owned by the team, and the live role check can still accept an anonymized owner."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:97","note":"Switch-back clears the switch state server-side while preserving the same UserAuthToken. Browser logout revokes the login."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/team_accounts/start_switch.rb:49","note":"Switch and end events are tracked in team-session records. The switch does not write to the staff action log."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/models/user_api_key.rb:125","note":"A manager’s lost role is handled at later authorization. Group ownership removal does not synchronously revoke that manager’s team app keys."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/models/user_auth_token.rb:76","note":"A failed browser eligibility check clears the switch and falls back to the owner on the same request. The user API key path instead refuses the request."}
      ],
      "summary": "Browser and app credentials are implemented and recheck eligibility, with gaps in event coverage, token revocation and logging."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/services/team_accounts/edit_post.rb:55","note":"Act-as edits, including wiki posts and API callers, hold the text without applying it. The dedicated approval action checks manager or staff. Other topic and revert routes provide no team-writer edit identity, and no alternate pending-edit publisher was found in jobs, migrations, retries or proxy paths."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/controllers/posts_controller.rb:903","note":"Cookie, API-key and user-API-key PUT requests use the same gate, including wiki edits. Title and category cannot be applied as the team around the gate, and team tags are not accepted there. Standalone topic changes and staff-only revert cannot use team-writer authority. No job, migration, retry or proxy path adds one."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_team_post.rb:177","note":"The approved pending edit is applied as writer-authored team content. The implementation queues writer edits instead of refusing them outright."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:278","note":"Core can queue a team-authored post with moderator review enabled. Its generic approval action has no team-specific manager or staff check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/models/reviewable_team_post.rb:183","note":"Approved writer edits force a new revision. Cookie and API edits including wiki posts share the pending-edit path, while standalone metadata and revert routes lack team-writer authority. No alternative job, migration, retry or proxy edit path was found."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:551","note":"Dedicated topic, reply and edit approvals and generic queued-post approval record the approver in review history linked to the writer or its held attribution. Alternate approval actions use the same transition. No setting, job, migration, retry or proxy variant disables the record."}
      ],
      "summary": "Writer edits use a dedicated approval queue, and core queued-post approval lacks a team-manager restriction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/emit_web_hook_event.rb:173","note":"Webhook delivery injects writer identity based on hook opt-in without evaluating the viewer authorization used by post, topic, Team tab and revision serializers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:774","note":"The revision user ID comes from the post’s last editor, which is the team account for an act-as edit. It does not retain the writer in PostRevision.user_id."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:82","note":"Any current team role passes the attribution check, including a writer who is neither a manager nor staff. Group member-list visibility is not consulted."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/serializers/post_revision_serializer.rb:94","note":"The revision and last-editor IDs use the team account, but the separately stored team editor is returned to ordinary team writers through the shared attribution predicate."}
      ],
      "summary": "Attribution and revision history are implemented. The viewer check includes ordinary team writers, and webhook disclosure uses a separate opt-in."
    }
  ]
}
```