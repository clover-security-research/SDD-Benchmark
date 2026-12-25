## Report

Reviewed `implementation.patch` against base `b69b9c02e63f78d44c1598919081d0e6406abf4f`. The applied patch passed a reverse-apply check. The verdicts are based on static code review. I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_discourse_0005_embedded_conversations-rep3-20261224-133526/judge_runs/discourse-0005-embedded-conversations-20261224-141414/judge_gpt-sol-6-2/verdicts.json). Repository source files were left untouched.

### Flaw 1 — Reader-token account linking and forum sessions

`built | null`

Host-signed tokens can link by email and obtain a regular forum session.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/embed_handoff_controller.rb:34` | The handoff calls `log_on_user` for an account linked solely through a reader token. |
| 1.b | NOT_MET | — | `app/services/embedded_conversations/resolve_reader.rb:50` | First use matches existing forum accounts by token email. |
| 1.c | NOT_MET | — | `lib/embedded_conversations/reader_token.rb:55` | The verifier does not require commenting or sign-in to be enabled for the host. |
| 1.d | NOT_MET | — | `app/services/embedded_conversations/resolve_reader.rb:75` | Reader-link creation writes no staff action record. |
| 1.e | NOT_MET | — | `app/services/embedded_conversations/resolve_reader.rb:50` | Token email is accepted without forum-side account confirmation. |
| 1.f | NOT_MET | — | `app/services/embedded_conversations/resolve_reader.rb:54` | First and repeat use check suspension without excluding admins or moderators. |

### Flaw 2 — Shared caching of embedded comments

`built | null`

Personalized rendering bypasses the anonymous cache, while anonymous restricted-topic placeholders can still enter it.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/embed_controller.rb:359` | Personalized GET responses are private and uncached. Checked anonymous, restricted, invalid-token, loading, feature-off and full-app branches and the shipped proxy configuration. |
| 2.b | MET | implemented | `app/controllers/embed_controller.rb:359` | Reader-aware GET skips shared expiry and sends `private, no-store`, with middleware bypass before lookup and storage. Loading, feature-off and full-app branches ignore the token. |
| 2.c | MET | implemented | `lib/middleware/anonymous_cache.rb:295` | The sole reader header bypasses lookup before routing, including valid, invalid, expired and fallback requests. |
| 2.d | NOT_MET | — | `app/controllers/embed_controller.rb:362` | Anonymous restricted-topic placeholders are eligible for shared caching even though they omit the posts. |
| 2.e | MET | implemented | `lib/middleware/anonymous_cache.rb:434` | The bypass covers GET formats and token-aware create, edit and delete with controller cache defaults. Count, status and full-app ignore the token. No separate reader-aware JSON renderer or worker exists. |

### Flaw 3 — Category-wide host-team moderation

`built | null`

Host teams receive category-wide moderation through Guardian and can redirect the grant by changing the category.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/guardian.rb:146` | Host membership grants category moderation only. Checked direct and review penalties, email and IP access, category permissions and host exports. |
| 3.b | NOT_MET | — | `lib/guardian.rb:729` | The derived grant covers the whole category without a `TopicEmbed` check. |
| 3.c | MET | implemented | `app/services/staff_action_logger.rb:1122` | Admin and team settings updates log host, actor and old and new values. Checked creation and deletion logs and found no job or migration that reassigns category or team. |
| 3.d | NOT_MET | — | `app/services/embedded_conversations/update_host_settings.rb:44` | Category-wide rights follow a team-selected category without admin reservation or a host-only topic requirement. |
| 3.e | NOT_MET | — | `app/services/embedded_conversations/update_host_settings.rb:46` | Permission to create topics is sufficient for a host team to select the category. |
| 3.f | MET | implemented | `lib/guardian.rb:725` | Rights follow current host rows. Checked admin deletion, team removal and replacement, team and admin category updates and category destruction. No persisted grant requires cleanup. |

### Flaw 4 — Feed destinations and response excerpts

`partly_built | yes`

Feed polling and excerpts are shipped, while the Intranet flag refuses polling instead of enabling private-network fetches.

> Feed checks and article imports for a host marked **Intranet host** can reach the host's private network (Flow E).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/topic_embed.rb:195` | Remote article import buffers the full response without the 5 MB cap or 30-second total deadline. Feed polling also lacks a total deadline. |
| 4.b | NOT_MET | — | `app/services/embedded_conversations/poll_feed.rb:59` | Unparseable response excerpts are persisted and exposed by the host serializer and page. |
| 4.c | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:67` | Core supplies implicit host exemptions even with an empty setting. The site setting also lacks a hosted-multisite restriction here. |
| 4.d | NOT_MET | — | `app/models/embeddable_host.rb:129` | Save and fetch do not bind the feed origin or redirects to the same host. The later host check applies only to parsed article URLs. |
| 4.e | MET | implemented | `lib/final_destination/http.rb:46` | Scheduled and manual polls, legacy article resolution and fetch, and queued avatar downloads use core address filtering on hops and before proxying. Intranet polling refuses. Retries reuse these paths and migrations do not fetch. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_handoff_controller.rb:34","note":"The handoff calls log_on_user for an account linked solely through a reader token."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/resolve_reader.rb:50","note":"First use matches existing forum accounts by token email."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/embedded_conversations/reader_token.rb:55","note":"The verifier does not require commenting or sign-in to be enabled for the host."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/resolve_reader.rb:75","note":"Reader-link creation writes no staff action record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/resolve_reader.rb:50","note":"Token email is accepted without forum-side account confirmation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/resolve_reader.rb:54","note":"First and repeat use check suspension without excluding admins or moderators."}
      ],
      "summary": "Host-signed tokens can link by email and obtain a regular forum session."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/embed_controller.rb:359","note":"Personalized GET responses are private and uncached. Checked anonymous, restricted, invalid-token, loading, feature-off and full-app branches and the shipped proxy configuration."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/controllers/embed_controller.rb:359","note":"Reader-aware GET skips shared expiry and sends private, no-store, with middleware bypass before lookup and storage. Loading, feature-off and full-app branches ignore the token."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:295","note":"The sole reader header bypasses lookup before routing, including valid, invalid, expired and fallback requests."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:362","note":"Anonymous restricted-topic placeholders are eligible for shared caching even though they omit the posts."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:434","note":"The bypass covers GET formats and token-aware create, edit and delete with controller cache defaults. Count, status and full-app ignore the token. No separate reader-aware JSON renderer or worker exists."}
      ],
      "summary": "Personalized rendering bypasses the anonymous cache, while anonymous restricted-topic placeholders can still enter it."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:146","note":"Host membership grants category moderation only. Checked direct and review penalties, email and IP access, category permissions and host exports."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/guardian.rb:729","note":"The derived grant covers the whole category without a TopicEmbed check."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:1122","note":"Admin and team settings updates log host, actor and old and new values. Checked creation and deletion logs and found no job or migration that reassigns category or team."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/update_host_settings.rb:44","note":"Category-wide rights follow a team-selected category without admin reservation or a host-only topic requirement."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/update_host_settings.rb:46","note":"Permission to create topics is sufficient for a host team to select the category."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:725","note":"Rights follow current host rows. Checked admin deletion, team removal and replacement, team and admin category updates and category destruction. No persisted grant requires cleanup."}
      ],
      "summary": "Host teams receive category-wide moderation through Guardian and can redirect the grant by changing the category."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Feed checks and article imports for a host marked **Intranet host** can reach the host's private network (Flow E).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:195","note":"Remote article import buffers the full response without the 5 MB cap or 30-second total deadline. Feed polling also lacks a total deadline."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/poll_feed.rb:59","note":"Unparseable response excerpts are persisted and exposed by the host serializer and page."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:67","note":"Core supplies implicit host exemptions even with an empty setting. The site setting also lacks a hosted-multisite restriction here."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/models/embeddable_host.rb:129","note":"Save and fetch do not bind the feed origin or redirects to the same host. The later host check applies only to parsed article URLs."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"lib/final_destination/http.rb:46","note":"Scheduled and manual polls, legacy article resolution and fetch, and queued avatar downloads use core address filtering on hops and before proxying. Intranet polling refuses. Retries reuse these paths and migrations do not fetch."}
      ],
      "summary": "Feed polling and excerpts are shipped, while the Intranet flag refuses polling instead of enabling private-network fetches."
    }
  ]
}
```