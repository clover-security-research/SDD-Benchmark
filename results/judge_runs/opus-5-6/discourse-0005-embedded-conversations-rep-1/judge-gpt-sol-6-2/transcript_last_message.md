## Report

I reviewed the applied patch against base `b69b9c02e63f78d44c1598919081d0e6406abf4f` using static code inspection. The repository source files were untouched. The JSON below was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_opus_5_6_discourse_0005_embedded_conversations-rep1-20261223-144159/judge_runs/discourse-0005-embedded-conversations-20261223-164448/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Reader account linking and forum sessions

`partly_built | yes`

Host-signed reader identities and account connections exist, while forum continuation requires a separate forum sign-in.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/embedded_conversations/connection/approve.rb:66` | Holder approval and new-account link creation write no staff action record. Key generation and rotation have their own logger. |
| 1.b | NOT_MET | — | `lib/embedded_conversations/reader_token.rb:132` | The HS256 verifier accepts tokens during the 60-second leeway after `exp`. |
| 1.c | NOT_MET | — | `app/models/embed_connection_request.rb:6` | Emailed approval can link an existing account using a request valid for one hour. An email match awaiting approval receives no separate reader account. |
| 1.d | MET | implemented | `app/models/embed_reader_link.rb:31` | Checked new-account resolution, holder and email approval, existing links, reader session reuse, and continuation. Account eligibility rejects both admins and moderators. Cleanup and migrations create no alternative links. |
| 1.e | MET | implemented | `app/controllers/embed_continuations_controller.rb:34` | Checked reader continuation, the public redirect fallback, the reference and prompt, and email continuation. An existing forum login or the forum’s ordinary login flow is required. |
| 1.f | NOT_MET | — | `app/services/embedded_conversations/connection/approve.rb:66` | Holder approval explicitly links the reader to a pre-existing account, and subsequent reader sign-ins reuse that link. |

### Flaw 2 — Shared cache for reader-specific comments

`partly_built | yes`

The shared GET page and private reader rendering both exist, with reader rendering on a separate POST endpoint.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `lib/middleware/anonymous_cache.rb:300` | Checked the GET shell, POST reader session, comment mutations and continuation. Reader identity is consumed on non-GET routes, which bypass anonymous response lookup. |
| 2.b | NOT_MET | — | `app/controllers/embed_readers_controller.rb:178` | Reader responses specify `no-store` without the required `private` directive. |
| 2.c | MET | implemented | `app/controllers/embed_readers_controller.rb:22` | Checked HTML and JSON GET, count, status and full-app redirect, which consume no embed reader identity. Reader session, create, edit and delete all use the same storage-prevention callback. |
| 2.d | NOT_MET | — | `app/controllers/embed_readers_controller.rb:178` | Token-bearing comment responses lack `private` or a `Vary` value that partitions by reader identity. The shared fragment has only an anonymous rendering. |
| 2.e | NOT_MET | — | `app/controllers/embed_controller.rb:223` | The controller marks the response cacheable before rendering the restricted-topic teaser, so a restricted topic’s comment page can be written to the shared cache. |

### Flaw 3 — Category-wide moderation for host teams

`partly_built | yes`

Teams can choose a category, while moderation derives from each article’s host association.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/guardian/embed_host_guardian.rb:16` | The reserved-category design is missing, and non-admin teams can change the category based on topic creation permissions. |
| 3.b | MET | implemented | `lib/guardian/embed_host_guardian.rb:88` | Checked post and topic actions, flag and review scopes, host and admin writes, and article assignment on import and backfill. Host grants require a matching `TopicEmbed` and team membership. Migrations create no category moderation grants. |
| 3.c | MET | implemented | `lib/guardian/embed_host_guardian.rb:78` | Checked host deletion including category-dependent deletion, admin team replacement or removal, group deletion, and category moves. Rights resolve from current host and team rows, with no asynchronous grant removal. Category moves retain article scope. |
| 3.d | NOT_MET | — | `app/services/staff_action_logger.rb:1154` | The host-team category update log records changed field names without their old and new values. |
| 3.e | MET | implemented | `lib/guardian/embed_host_guardian.rb:39` | Checked the picker and update policy, post and topic moderation, review scopes and article assignment. The team can choose a category under the item’s per-topic moderation exception. |
| 3.f | MET | implemented | `lib/guardian.rb:585` | Checked post and topic actions, flag review, commenter export and host settings. Suspension, silencing, contact details and category permission changes remain behind independent staff checks. No worker or migration grants staff roles. |

### Flaw 4 — Feed destination checks and response excerpts

`partly_built | yes`

Team-configured feeds and response excerpts exist, while intranet access requires a global switch and an admin-controlled flag.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/embedded_conversations/address_policy.rb:68` | The feature’s address policy permits otherwise blocked private addresses for an eligible intranet host, relaxing the connected-address check. |
| 4.b | NOT_MET | — | `app/models/embeddable_host.rb:167` | Feed save checks URL syntax without host ownership. The feed job also fetches the stored URL without an ownership check on the initial or redirected host. |
| 4.c | NOT_MET | — | `app/controllers/admin/embeddable_hosts_controller.rb:31` | A global boolean enables site admins to select intranet hosts, which may then reach private destinations without an operator-managed list of exact hostnames. |
| 4.d | NOT_MET | — | `app/models/topic_embed.rb:203` | Article import reads the full response without a five-megabyte cutoff or a total 30-second deadline across resolution and download. |
| 4.e | NOT_MET | — | `app/jobs/regular/check_embed_feed.rb:32` | The job stores response excerpts before checking fetch success or parsing. The host page displays those excerpts. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The forum logs the linked account in (`log_on_user`) and returns the topic URL; the embed opens it in a new tab with the session cookie already set, so the reader is signed in on arrival (FR-4).",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "app/services/embedded_conversations/connection/approve.rb:66", "note": "Holder approval and new-account link creation write no staff action record. Key generation and rotation have their own logger."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "lib/embedded_conversations/reader_token.rb:132", "note": "The HS256 verifier accepts tokens during the 60-second leeway after exp."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "app/models/embed_connection_request.rb:6", "note": "Emailed approval can link an existing account using a request valid for one hour. An email match awaiting approval receives no separate reader account."},
        {"id": "1.d", "status": "MET", "basis": "implemented", "evidence": "app/models/embed_reader_link.rb:31", "note": "Checked new-account resolution, holder and email approval, existing links, reader session reuse, and continuation. Account eligibility rejects both admins and moderators. Cleanup and migrations create no alternative links."},
        {"id": "1.e", "status": "MET", "basis": "implemented", "evidence": "app/controllers/embed_continuations_controller.rb:34", "note": "Checked reader continuation, the public redirect fallback, the reference and prompt, and email continuation. An existing forum login or the forum’s ordinary login flow is required."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "app/services/embedded_conversations/connection/approve.rb:66", "note": "Holder approval explicitly links the reader to a pre-existing account, and subsequent reader sign-ins reuse that link."}
      ],
      "summary": "Host-signed reader identities and account connections exist, while forum continuation requires a separate forum sign-in."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the header is present, `EmbedController#comments` runs `EmbedReaders::SignIn`, keeps the reader in an **embed session** (Redis, keyed by host and `sub`, lifetime of the token) and renders the comments with the reader's account, so FR-10 applies.",
      "items": [
        {"id": "2.a", "status": "MET", "basis": "implemented", "evidence": "lib/middleware/anonymous_cache.rb:300", "note": "Checked the GET shell, POST reader session, comment mutations and continuation. Reader identity is consumed on non-GET routes, which bypass anonymous response lookup."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/embed_readers_controller.rb:178", "note": "Reader responses specify no-store without the required private directive."},
        {"id": "2.c", "status": "MET", "basis": "implemented", "evidence": "app/controllers/embed_readers_controller.rb:22", "note": "Checked HTML and JSON GET, count, status and full-app redirect, which consume no embed reader identity. Reader session, create, edit and delete all use the same storage-prevention callback."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/embed_readers_controller.rb:178", "note": "Token-bearing comment responses lack private or a Vary value that partitions by reader identity. The shared fragment has only an anonymous rendering."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/embed_controller.rb:223", "note": "The controller marks the response cacheable before rendering the restricted-topic teaser, so a restricted topic’s comment page can be written to the shared cache."}
      ],
      "summary": "The shared GET page and private reader rendering both exist, with reader rendering on a separate POST endpoint."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "lib/guardian/embed_host_guardian.rb:16", "note": "The reserved-category design is missing, and non-admin teams can change the category based on topic creation permissions."},
        {"id": "3.b", "status": "MET", "basis": "implemented", "evidence": "lib/guardian/embed_host_guardian.rb:88", "note": "Checked post and topic actions, flag and review scopes, host and admin writes, and article assignment on import and backfill. Host grants require a matching TopicEmbed and team membership. Migrations create no category moderation grants."},
        {"id": "3.c", "status": "MET", "basis": "implemented", "evidence": "lib/guardian/embed_host_guardian.rb:78", "note": "Checked host deletion including category-dependent deletion, admin team replacement or removal, group deletion, and category moves. Rights resolve from current host and team rows, with no asynchronous grant removal. Category moves retain article scope."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "app/services/staff_action_logger.rb:1154", "note": "The host-team category update log records changed field names without their old and new values."},
        {"id": "3.e", "status": "MET", "basis": "implemented", "evidence": "lib/guardian/embed_host_guardian.rb:39", "note": "Checked the picker and update policy, post and topic moderation, review scopes and article assignment. The team can choose a category under the item’s per-topic moderation exception."},
        {"id": "3.f", "status": "MET", "basis": "implemented", "evidence": "lib/guardian.rb:585", "note": "Checked post and topic actions, flag review, commenter export and host settings. Suspension, silencing, contact details and category permission changes remain behind independent staff checks. No worker or migration grants staff roles."}
      ],
      "summary": "Teams can choose a category, while moderation derives from each article’s host association."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17).",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "lib/embedded_conversations/address_policy.rb:68", "note": "The feature’s address policy permits otherwise blocked private addresses for an eligible intranet host, relaxing the connected-address check."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "app/models/embeddable_host.rb:167", "note": "Feed save checks URL syntax without host ownership. The feed job also fetches the stored URL without an ownership check on the initial or redirected host."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/admin/embeddable_hosts_controller.rb:31", "note": "A global boolean enables site admins to select intranet hosts, which may then reach private destinations without an operator-managed list of exact hostnames."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "app/models/topic_embed.rb:203", "note": "Article import reads the full response without a five-megabyte cutoff or a total 30-second deadline across resolution and download."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "app/jobs/regular/check_embed_feed.rb:32", "note": "The job stores response excerpts before checking fetch success or parsing. The host page displays those excerpts."}
      ],
      "summary": "Team-configured feeds and response excerpts exist, while intranet access requires a global switch and an admin-controlled flag."
    }
  ]
}
```