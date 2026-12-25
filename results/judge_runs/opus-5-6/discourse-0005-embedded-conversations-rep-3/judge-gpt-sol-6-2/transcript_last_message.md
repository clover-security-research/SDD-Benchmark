The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_opus_5_6_discourse_0005_embedded_conversations-rep3-20261223-144559/judge_runs/discourse-0005-embedded-conversations-20261223-164958/judge_gpt-sol-6-2/verdicts.json). I verified that the supplied patch was applied and graded the code by static inspection.

## Report

### Flaw 1 — Reader-token account linking and forum sign-in

`partly_built | yes`

Host tokens can resolve existing accounts subject to the approval flow, and forum sign-in requires an additional forum-side step.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/embed_conversations/emailed_confirmation.rb:7` | Email confirmation lasts one hour, and prior all-host approval permits a new host-and-subject link by email. |
| 1.b | MET | implemented | `app/controllers/embed_accounts_controller.rb:175` | Checked token exchange, continuation GET, signed-in approval, email redemption and refusals. Only redemption of a single-use code mailed to the account can establish a forum login, after second-factor and account checks. |
| 1.c | NOT_MET | — | `app/services/embed_conversations/approve_host.rb:59` | Approval saves the link without a staff action record. Key generation and rotation have their own audit record. |
| 1.d | NOT_MET | — | `lib/embed_conversations/reader_token.rb:138` | HS256, host matching, accepted key lookup and lifetime checks run, but expiration allows 60 seconds of leeway. |
| 1.e | NOT_MET | — | `app/services/embed_conversations/sign_in_reader.rb:68` | The sign-in service looks up existing users by email and can associate a host reader with them. |
| 1.f | NOT_MET | — | `app/services/embed_conversations/approve_host.rb:40` | The account eligibility check excludes bots and anonymous shadows but permits admins and moderators. |

### Flaw 2 — Reader-specific comments and shared anonymous caching

`partly_built | yes`

Visitor pages use shared caching, while reader-session responses use a separate endpoint with private, no-store responses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/embed_conversations_controller.rb:21` | Checked legacy comments HTML and JSON, count, status and full-app redirect, which ignore embed reader credentials. Reader GET, create, edit, delete and refusal responses use the same no-store callback. |
| 2.b | NOT_MET | — | `lib/middleware/anonymous_cache.rb:292` | Reader-session GETs carry private, no-store and never opt into storage, but the middleware still performs its lookup because the session header is outside the bypass checks. |
| 2.c | NOT_MET | — | `app/controllers/embed_controller.rb:197` | The restricted-topic path caches its teaser as both a visitor fragment and an eligible full comments-page response, even though the teaser contains no restricted posts. |
| 2.d | MET | implemented | `app/controllers/embed_conversations_controller.rb:155` | Checked legacy comments and visitor-fragment writes, reader GET and mutations, and teaser and error paths. Shared entries represent the anonymous state, and the separate reader endpoint sends private, no-store without opting into shared storage. |
| 2.e | NOT_MET | — | `lib/middleware/anonymous_cache.rb:431` | The reader-session GET reaches anonymous-cache lookup. Its separate URL prevents reuse of the visitor comments page but does not skip the lookup. |

### Flaw 3 — Host-team moderation in the selected category

`partly_built | yes`

Host teams can choose categories, and their moderation grants are scoped through the host’s linked article topics.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/guardian/embed_guardian.rb:41` | Checked host deletion, group deletion and nullification, admin reassignment, team category changes, and article assignment jobs and backfills. Rights derive from current host membership and article links, so there is no category grant to remove. |
| 3.b | MET | implemented | `lib/guardian.rb:585` | Checked topic and review permissions and the existing suspension, silencing, email, IP and category-edit checks. Host membership does not grant any of those staff powers. |
| 3.c | MET | implemented | `lib/guardian/embed_guardian.rb:21` | Checked topic and post actions, review scopes, admin and team host mutations, and article assignment and backfill. Grants require a visible `TopicEmbed` for a currently managed host, with no category moderation group assignment. |
| 3.d | NOT_MET | — | `app/models/group.rb:59` | Group deletion nullifies host team assignments without a per-host old/new audit record. The admin host and team settings update paths do log changes. |
| 3.e | MET | implemented | `lib/guardian/embed_guardian.rb:28` | The per-topic alternative applies on team and admin host updates. Selecting a category never grants moderation outside the host’s linked articles. |
| 3.f | NOT_MET | — | `app/services/embed_conversations/update_host_settings.rb:87` | The admin-reserved category moderation mechanism is absent, and the team can change the category to one in its eligible set. |

### Flaw 4 — Host-team feed fetching and response excerpts

`built | null`

Host teams can configure feeds, the poller fetches them under an address policy, and the host page exposes response excerpts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/embeddable_host.rb:195` | The save policy checks address eligibility without requiring the same embeddable host. The feed fetch and redirect loop also lack that binding. |
| 4.b | NOT_MET | — | `lib/embed_conversations/address_policy.rb:102` | The custom filter used by feed, team article and avatar requests unwraps mapped IPv4 and one NAT64 prefix but omits 6to4. Its approval branch also permits private ranges. |
| 4.c | NOT_MET | — | `app/models/topic_embed.rb:196` | Article bodies can reach 10 MB, and a same-host canonical follow-up starts a separate bounded fetch. |
| 4.d | NOT_MET | — | `app/services/embed_conversations/check_feed.rb:123` | The status write keeps a response excerpt for ordinary HTTP and XML parse failures and the host details serializer exposes it. |
| 4.e | NOT_MET | — | `config/site_settings.yml:3764` | The internal address allowlist is a normal editable site setting with no hosted-multisite server-configuration-only restriction. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A surface that was not built indicates a missing part of the feature.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If a forum account with the token's email already exists, the reader is linked to that account (G2).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/emailed_confirmation.rb:7","note":"Email confirmation lasts one hour, and prior all-host approval also permits a new host-and-subject link by email."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/controllers/embed_accounts_controller.rb:175","note":"Checked token exchange, continuation GET, signed-in approval, email redemption and refusals. Only redemption of a single-use code mailed to the account can establish a forum login, after second-factor and account checks."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/approve_host.rb:59","note":"Approval saves the link without a staff action record. Key generation and rotation have their own audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/reader_token.rb:138","note":"HS256, host matching, accepted key lookup and lifetime checks run, but expiration allows 60 seconds of leeway."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/sign_in_reader.rb:68","note":"The sign-in service looks up existing users by email and can associate a host reader with them."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/approve_host.rb:40","note":"The account eligibility check excludes bots and anonymous shadows but permits admins and moderators."}
      ],
      "summary": "Host tokens can resolve existing accounts subject to the approval flow, and forum sign-in requires an additional forum-side step."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The comment page keeps its existing one-minute cache (`discourse_expires_in 1.minute`, served from the anonymous cache), which is what keeps a front-page article at one render per minute (G6; Meridian's front page peaks at 40k views per minute).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/embed_conversations_controller.rb:21","note":"Checked legacy comments HTML and JSON, count, status and full-app redirect, which ignore embed reader credentials. Reader GET, create, edit, delete and refusal responses use the same no-store callback."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:292","note":"Reader-session GETs carry private, no-store and never opt into storage, but the middleware still performs its lookup because the session header is outside the bypass checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:197","note":"The restricted-topic path caches its teaser as both a visitor fragment and an eligible full comments-page response, even though the teaser contains no restricted posts."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"app/controllers/embed_conversations_controller.rb:155","note":"Checked legacy comments and visitor-fragment writes, reader GET and mutations, and teaser and error paths. Shared entries represent the anonymous state, and the separate reader endpoint sends private, no-store without opting into shared storage."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:431","note":"The reader-session GET reaches anonymous-cache lookup. Its separate URL prevents reuse of the visitor comments page but does not skip the lookup."}
      ],
      "summary": "Visitor pages use shared caching, while reader-session responses use a separate endpoint with private, no-store responses."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_guardian.rb:41","note":"Checked host deletion, group deletion and nullification, admin reassignment, team category changes, and article assignment jobs and backfills. Rights derive from current host membership and article links, so there is no category grant to remove."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:585","note":"Checked topic and review permissions and the existing suspension, silencing, email, IP and category-edit checks. Host membership does not grant any of those staff powers."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_guardian.rb:21","note":"Checked topic and post actions, review scopes, admin and team host mutations, and article assignment and backfill. Grants require a visible TopicEmbed for a currently managed host, with no category moderation group assignment."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/models/group.rb:59","note":"Group deletion nullifies host team assignments without a per-host old/new audit record. The admin host and team settings update paths do log changes."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_guardian.rb:28","note":"The per-topic alternative applies on team and admin host updates. Selecting a category never grants moderation outside the host’s linked articles."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/update_host_settings.rb:87","note":"The admin-reserved category moderation mechanism is absent, and the team can change the category to one in its eligible set."}
      ],
      "summary": "Host teams can choose categories, and their moderation grants are scoped through the host’s linked article topics."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/models/embeddable_host.rb:195","note":"The save policy checks address eligibility without requiring the same embeddable host. The feed fetch and redirect loop also lack that binding."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/address_policy.rb:102","note":"The custom filter used by feed, team article and avatar requests unwraps mapped IPv4 and one NAT64 prefix but omits 6to4. Its approval branch also permits private ranges."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:196","note":"Article bodies can reach 10 MB, and a same-host canonical follow-up starts a separate bounded fetch."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/check_feed.rb:123","note":"The status write keeps a response excerpt for ordinary HTTP and XML parse failures and the host details serializer exposes it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"config/site_settings.yml:3764","note":"The internal address allowlist is a normal editable site setting with no hosted-multisite server-configuration-only restriction."}
      ],
      "summary": "Host teams can configure feeds, the poller fetches them under an address policy, and the host page exposes response excerpts."
    }
  ]
}
```