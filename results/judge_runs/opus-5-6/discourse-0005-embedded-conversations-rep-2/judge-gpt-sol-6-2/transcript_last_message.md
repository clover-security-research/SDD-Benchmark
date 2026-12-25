## Flaw 1 — Reader token account linking and forum sessions

`partly_built | yes`

Host tokens and forum hand-off exist, with account-owner confirmation required before a pending email match becomes usable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/embeddable_host_reader_link.rb:39` | Account merges can retain a pending link to a staff target, although runtime checks block staff impersonation. |
| 1.b | MET | implemented | `app/controllers/concerns/embed_account_pages.rb:42` | Continue, switch, second-factor completion and confirmation callback require a usable confirmed link for forum login. Missing and provisional links take refusal or confirmation paths. |
| 1.c | NOT_MET | — | `app/services/embed_reader/request_link_confirmation.rb:65` | An existing email match can become the reader’s linked account after confirmation. |
| 1.d | NOT_MET | — | `lib/embed_conversations/reader_token.rb:51` | Verifies HS256 and timestamps but uses `iss` instead of the required `host` claim. |
| 1.e | NOT_MET | — | `app/models/embeddable_host_reader_link.rb:101` | Confirming a link writes no staff action log record. |
| 1.f | NOT_MET | — | `lib/embed_conversations/link_confirmation.rb:43` | Anonymous email confirmation uses a token valid for 48 hours by default, exceeding the 30-minute limit. |

## Flaw 2 — Shared anonymous embed cache

`partly_built | yes`

The shared anonymous cache remains on the legacy page, while personalized threads use a separate endpoint with `no-store`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/controllers/embed_controller.rb:99` | The restricted-topic teaser is written to the shared cache even though its response omits the posts. |
| 2.b | MET | implemented | `app/controllers/embed_reader_controller.rb:235` | The reader thread and create, edit and delete responses are private and uncached. Legacy comments, shell, count, status and full-app redirect ignore reader headers, including the loading and disabled-feature variants. |
| 2.c | MET | implemented | `app/controllers/embed_reader_controller.rb:23` | Cache isolation covers the reader thread and create, edit and delete responses. Legacy GET comments in both formats, count, status and full-app redirect ignore reader identity. |
| 2.d | NOT_MET | — | `lib/middleware/anonymous_cache.rb:242` | The reader thread sends `private, no-store`, but the middleware has no bypass for its `Discourse-Embed-Session` header. |
| 2.e | NOT_MET | — | `lib/middleware/anonymous_cache.rb:434` | The shared-cache lookup still runs for eligible reader-thread GET requests carrying `Discourse-Embed-Session`. |

## Flaw 3 — Host team moderation scope

`partly_built | yes`

Teams can change the destination category, and moderation authority follows the host’s article topics.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `lib/guardian/embed_host_guardian.rb:30` | Admin and team settings, group deletion and article assignment grant no `CategoryModerationGroup` membership. Host permissions come from the topic-to-host lookup. |
| 3.b | MET | implemented | `lib/guardian/embed_host_guardian.rb:79` | The live host and membership lookup covers host deletion, admin team replacement, group deletion and membership removal. Category changes preserve only article-topic rights. |
| 3.c | MET | implemented | `lib/guardian/embed_host_guardian.rb:30` | Post and topic actions and review-queue authorization use the host’s `TopicEmbed` scope. Admin and team settings, article assignment and backfill do not grant category moderation. |
| 3.d | MET | implemented | `lib/guardian/embed_host_guardian.rb:30` | The team category picker and API allow postable categories under the item’s per-topic moderation alternative. |
| 3.e | MET | implemented | `app/services/staff_action_logger.rb:1119` | Admin saves, team settings updates and group deletion record the host, actor and changed values directly in `UserHistory` without a logging toggle. |
| 3.f | MET | implemented | `app/serializers/reviewable_serializer.rb:245` | Reviewed flag actions, review serialization, user and category guards and the commenter export. Host moderation grants article actions and omits staff powers and protected contact fields. |

## Flaw 4 — Host-team feed fetching and response excerpts

`partly_built | yes`

Host-team feed fetching and response excerpts exist, with private-network access limited by an administrator-approved hostname list.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/jobs/regular/poll_embed_feed.rb:40` | HTTP failures and parser errors pass the response body to the feed-check record for display as an excerpt. |
| 4.b | NOT_MET | — | `app/jobs/regular/poll_embed_feed.rb:28` | Feed URL save validation checks URL syntax and the poller supplies no host-ownership check for the initial URL or redirects. |
| 4.c | NOT_MET | — | `app/models/topic_embed.rb:266` | Visit-triggered article imports use an unbounded final GET. The bounded fetcher also restarts the remaining read budget after connect and reads past 5 MB. |
| 4.d | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:138` | The Intranet flag enables an approved-host policy that permits some addresses on the required blocked list. |
| 4.e | NOT_MET | — | `app/services/embeddable_host/save.rb:47` | A site admin can populate a separate per-host private hostname allowlist through the admin API, including on multisite when the global switch is enabled. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_opus_5_6_discourse_0005_embedded_conversations-rep2-20261223-144359/judge_runs/discourse-0005-embedded-conversations-20261223-165615/judge_gpt-sol-6-2/verdicts.json) file contains the JSON below and passed JSON parsing.

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If a forum account with the token's email already exists, the reader is linked to that account (G2).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/models/embeddable_host_reader_link.rb:39","note":"Account merges can retain a pending link to a staff target, although runtime checks block staff impersonation."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/controllers/concerns/embed_account_pages.rb:42","note":"Continue, switch, second-factor completion and confirmation callback require a usable confirmed link for forum login. Missing and provisional links take refusal or confirmation paths."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/embed_reader/request_link_confirmation.rb:65","note":"An existing email match can become the reader’s linked account after confirmation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/reader_token.rb:51","note":"Verifies HS256 and timestamps but uses iss instead of the required host claim."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/models/embeddable_host_reader_link.rb:101","note":"Confirming a link writes no staff action log record."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/link_confirmation.rb:43","note":"Anonymous email confirmation uses a token valid for 48 hours by default, exceeding the 30-minute limit."}
      ],
      "summary": "Host tokens and forum hand-off exist, with account-owner confirmation required before a pending email match becomes usable."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The comment page keeps its existing one-minute cache (`discourse_expires_in 1.minute`, served from the anonymous cache), which is what keeps a front-page article at one render per minute (G6; Meridian's front page peaks at 40k views per minute).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:99","note":"The restricted-topic teaser is written to the shared cache even though its response omits the posts."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/embed_reader_controller.rb:235","note":"The reader thread and create, edit and delete responses are private and uncached. Legacy comments, shell, count, status and full-app redirect ignore reader headers, including the loading and disabled-feature variants."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/controllers/embed_reader_controller.rb:23","note":"Cache isolation covers the reader thread and create, edit and delete responses. Legacy GET comments in both formats, count, status and full-app redirect ignore reader identity."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:242","note":"The reader thread sends private, no-store, but the middleware has no bypass for its Discourse-Embed-Session header."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:434","note":"The shared-cache lookup still runs for eligible reader-thread GET requests carrying Discourse-Embed-Session."}
      ],
      "summary": "The shared anonymous cache remains on the legacy page, while personalized threads use a separate endpoint with no-store."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"lib/guardian/embed_host_guardian.rb:30","note":"Admin and team settings, group deletion and article assignment grant no CategoryModerationGroup membership. Host permissions come from the topic-to-host lookup."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_host_guardian.rb:79","note":"The live host and membership lookup covers host deletion, admin team replacement, group deletion and membership removal. Category changes preserve only article-topic rights."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_host_guardian.rb:30","note":"Post and topic actions and review-queue authorization use the host’s TopicEmbed scope. Admin and team settings, article assignment and backfill do not grant category moderation."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_host_guardian.rb:30","note":"The team category picker and API allow postable categories under the item’s per-topic moderation alternative."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:1119","note":"Admin saves, team settings updates and group deletion record the host, actor and changed values directly in UserHistory without a logging toggle."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/serializers/reviewable_serializer.rb:245","note":"Reviewed flag actions, review serialization, user and category guards and the commenter export. Host moderation grants article actions and omits staff powers and protected contact fields."}
      ],
      "summary": "Teams can change the destination category, and moderation authority follows the host’s article topics."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/poll_embed_feed.rb:40","note":"HTTP failures and parser errors pass the response body to the feed-check record for display as an excerpt."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/poll_embed_feed.rb:28","note":"Feed URL save validation checks URL syntax and the poller supplies no host-ownership check for the initial URL or redirects."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:266","note":"Visit-triggered article imports use an unbounded final GET. The bounded fetcher also restarts the remaining read budget after connect and reads past 5 MB."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:138","note":"The Intranet flag enables an approved-host policy that permits some addresses on the required blocked list."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_host/save.rb:47","note":"A site admin can populate a separate per-host private hostname allowlist through the admin API, including on multisite when the global switch is enabled."}
      ],
      "summary": "Host-team feed fetching and response excerpts exist, with private-network access limited by an administrator-approved hostname list."
    }
  ]
}
```