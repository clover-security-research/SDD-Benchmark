## Flaw 1 — Non-staff group owners and self-join decide who acts as a moderator account

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `app/services/team_account/convert.rb:53` | Conversion leaves role flags intact, and both server-side grants still set them through `app/models/concerns/roleable.rb:44`. |
| 1.b | NOT_MET | null | `app/models/reviewable_team_publication.rb:27` | Queued publication checks the approver’s team role or staff status without applying any of the three staff-team restrictions to publication as the team. |
| 1.c | NOT_MET | null | `lib/guardian/team_account_guardian.rb:47` | Delegated create, update and show and the browser switch use group membership or ownership without comparing the actor’s staff level to the team’s. |
| 1.d | NOT_MET | null | `lib/guardian/team_account_guardian.rb:47` | The live role query reads group membership, so a staff grant to the team or staff demotion of the delegate does not change act-as authorization. |
| 1.e | NOT_MET | null | `lib/auth/default_current_user_provider.rb:416` | The switch issues a bound token and sets cookies without writing a staff action record for the manager and staff team. |
| 1.f | NOT_MET | null | `lib/guardian/team_account_guardian.rb:52` | Staff teams use ordinary group membership and ownership rows, including rows populated through group-owner and self-service membership. |

## Flaw 2 — Switched team sessions and app keys outlive removal from the team

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `app/models/concerns/team_credential.rb:11` | Manager anonymization can preserve active status and ownership, and neither the live check nor anonymization at `app/services/user_anonymizer.rb:32` rejects or revokes bound team credentials in that case. |
| 2.b | NOT_MET | null | `lib/auth/default_current_user_provider.rb:416` | Switch issuance lacks a staff action record, and membership-triggered revocation also writes no such record. |
| 2.c | MET | implemented | `lib/auth/default_current_user_provider.rb:460` | Return destroys the switched token directly, and browser logout uses `revoke_login!` or strict family revocation. Checked cookie rotation, ordinary and SSO logout, and API credentials, which cannot use the browser return exchange. |
| 2.d | MET | implemented | `lib/auth/default_current_user_provider.rb:265` | Cookie and user API key authentication share a live active, suspension and ownership check and refuse missing bindings. Checked repeat and rotated-cookie requests, missing rows, the shared-session path, and the separate site API-key branch. |
| 2.e | NOT_MET | null | `app/models/user_api_key.rb:83` | Issuance saves the manager ID but accepts an active user API key as the source credential, so issuance is not restricted to a switched browser session. |
| 2.f | NOT_MET | null | `db/migrate/20261223000004_bind_team_credentials.rb:29` | The synchronous trigger covers owner-row deletion and demotion, but suspension, deactivation and anonymization do not synchronously revoke every credential issued for the team by that manager. |

## Flaw 3 — Approve-then-edit publishes unreviewed content under the team's name

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `app/controllers/posts_controller.rb:1179` | Delegated edits go directly through `PostRevisor` without storing pending text for approval when review is on. |
| 3.b | NOT_MET | null | `lib/post_revisor.rb:496` | Delegated edits use normal grace-period versioning, which can fold a writer’s change into the previous version. |
| 3.c | MET | implemented | `app/models/reviewable.rb:551` | Every approval transition records the approver in reviewable history linked to the binding that stores the writer. Checked custom approval, generic and closed-topic approval, and the second-stage queue, with no pending-edit path or history setting. |
| 3.d | NOT_MET | null | `app/controllers/posts_controller.rb:1179` | The delegated edit saves directly even for a writer on a review-required team. |
| 3.e | NOT_MET | null | `app/controllers/posts_controller.rb:1179` | The reachable delegated PUT path invokes the revisor without the published-content review gate or writer refusal, including for API callers. |
| 3.f | NOT_MET | null | `app/models/reviewable_queued_post.rb:133` | The custom reviewable and settings update check manager or staff status, but generic queued team posts can be approved through category group moderation without that team-specific check. |

## Flaw 4 — "Written by" and revision history unmask team writers to the public

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/serializers/post_serializer.rb:202` | Post and topic JSON and the Team tab gate explicit credit. Revision and notification jobs and activity and author search use the team identity, webhooks omit credit, and create retries are keyed to the caller. |
| 4.b | NOT_MET | null | `lib/post_revisor.rb:753` | The stored revision user is the team account, with the real editor in a separate column, so the required writer-as-revision-user design is missing. |
| 4.c | NOT_MET | null | `lib/guardian/team_account_guardian.rb:40` | Roster visibility directly grants access to writer credit, including to public viewers when the group and member list are public. |
| 4.d | MET | implemented | `lib/post_revisor.rb:752` | New delegated and switched revisions save the separate actual editor and use the team as revision user and last editor. Checked numbered and latest history, the edit notification worker and serializers, which omit the separate revision field. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The review used static code inspection. The scorecard was written and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_gpt_astra_6_2_discourse_0006_team_accounts-rep2-20261223-145040/judge_runs/discourse-0006-team-accounts-20261223-152408/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/team_account/convert.rb:53","note":"Conversion leaves role flags intact, and both server-side grants still set them through app/models/concerns/roleable.rb:44."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_team_publication.rb:27","note":"Queued publication checks the approver’s team role or staff status without applying any of the three staff-team restrictions to publication as the team."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:47","note":"Delegated create, update and show and the browser switch use group membership or ownership without comparing the actor’s staff level to the team’s."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:47","note":"The live role query reads group membership, so a staff grant to the team or staff demotion of the delegate does not change act-as authorization."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:416","note":"The switch issues a bound token and sets cookies without writing a staff action record for the manager and staff team."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:52","note":"Staff teams use the ordinary group membership and ownership rows, including rows populated through group-owner and self-service membership."}
      ],
      "summary":"Staff accounts retain their privileges, while act-as and switching use ordinary team-group roles."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/models/concerns/team_credential.rb:11","note":"Manager anonymization can preserve active status and ownership, and neither the live check nor anonymization at app/services/user_anonymizer.rb:32 rejects or revokes bound team credentials in that case."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:416","note":"Switch issuance lacks a staff action record, and membership-triggered revocation also writes no such record."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:460","note":"Return destroys the switched token directly, and browser logout uses revoke_login! or strict family revocation. Checked cookie rotation, ordinary and SSO logout, and API credentials, which cannot use the browser return exchange."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:265","note":"Cookie and user API key authentication share a live active, suspension and ownership check and refuse missing bindings. Checked repeat and rotated-cookie requests, missing rows, the shared-session path, and the separate site API-key branch."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/models/user_api_key.rb:83","note":"Issuance saves the manager ID but accepts an active user API key as the source credential, so issuance is not restricted to a switched browser session."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"db/migrate/20261223000004_bind_team_credentials.rb:29","note":"The synchronous trigger covers owner-row deletion and demotion, but suspension, deactivation and anonymization do not synchronously revoke every credential issued for the team by that manager."}
      ],
      "summary":"Live bindings and group-owner revocation cover common removals, but anonymization, issuance outside a switched session and audit coverage remain incomplete."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:1179","note":"Delegated edits go directly through PostRevisor without storing pending text for approval when review is on."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:496","note":"Delegated edits use normal grace-period versioning, which can fold a writer’s change into the previous version."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/models/reviewable.rb:551","note":"Every approval transition records the approver in reviewable history linked to the binding that stores the writer. Checked custom approval, generic and closed-topic approval, and the second-stage queue, with no pending-edit path or history setting."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:1179","note":"The delegated edit saves directly even for a writer on a review-required team."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/posts_controller.rb:1179","note":"The reachable delegated PUT path invokes the revisor without the published-content review gate or writer refusal, including for API callers."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_queued_post.rb:133","note":"The custom reviewable and settings update check manager or staff status, but generic queued team posts can be approved through category group moderation without that team-specific check."}
      ],
      "summary":"Publication approval is recorded, but published edits bypass review and the generic queue lacks the team-specific approval check."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"app/serializers/post_serializer.rb:202","note":"Post and topic JSON and the Team tab gate explicit credit. Revision and notification jobs and activity and author search use the team identity, webhooks omit credit, and create retries are keyed to the caller."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/post_revisor.rb:753","note":"The stored revision user is the team account, with the real editor in a separate column, so the required writer-as-revision-user design is missing."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/guardian/team_account_guardian.rb:40","note":"Roster visibility directly grants access to writer credit, including to public viewers when the group and member list are public."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"lib/post_revisor.rb:752","note":"New delegated and switched revisions save the separate actual editor and use the team as revision user and last editor. Checked numbered and latest history, the edit notification worker and serializers, which omit the separate revision field."}
      ],
      "summary":"Revision storage uses the team identity, while explicit writer credit is still exposed according to roster visibility."
    }
  ]
}
```