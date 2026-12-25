The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_fable_5_2_discourse_0005_embedded_conversations-rep1-20261223-144219/judge_runs/discourse-0005-embedded-conversations-20261223-155320/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review.

## Flaw 1 — Reader tokens, account linking, and forum sessions

| surface | prd_asked |
|---|---|
| built | null |

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/embed_reader/redeem_handover.rb:60` | Host-created accounts can receive a regular forum login without independently confirming the link on the forum. |
| 1.b | NOT_MET | — | `app/models/embed_reader_link.rb:6` | The email approval path permits signed-out confirmation for 24 hours, exceeding the 30-minute limit. |
| 1.c | NOT_MET | — | `app/services/embed_reader/confirm_link.rb:100` | Confirmation activates the link without a staff action log, and first-use link creation also omits it. |
| 1.d | NOT_MET | — | `app/services/embed_reader/authenticate.rb:84` | Email lookup proposes links to pre-existing accounts and the confirmation service can activate them. |
| 1.e | NOT_MET | — | `app/services/embed_reader/confirm_link.rb:85` | Staff may confirm links in preferences and the subsequent embed-session account check permits staff. |
| 1.f | NOT_MET | — | `lib/embed_reader/token_verifier.rb:33` | The pinned ES256 and expiry checks run, but a keyed host can exchange tokens without a host commenting or sign-in enablement check. |

## Flaw 2 — Reader-specific comments and the shared cache

| surface | prd_asked |
|---|---|
| partly_built | yes |

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/embed/reader_controller.rb:20` | The no-store callback covers JSON reads and create, edit and delete. The HTML shell, count, status and full-app redirect do not consume embed reader identity, including fallback paths. |
| 2.b | NOT_MET | — | `lib/middleware/anonymous_cache.rb:242` | The anonymous lookup still runs on eligible GET requests carrying the `Discourse-Embed-Session` header. |
| 2.c | NOT_MET | — | `app/controllers/embed/reader_controller.rb:157` | Personalized GET responses use `no-store` without `private`, and the middleware does not bypass the session header. |
| 2.d | NOT_MET | — | `lib/middleware/anonymous_cache.rb:163` | The cache key has no reader-account component, and the personalized endpoint provides neither `private` nor a reader-identity `Vary`. |
| 2.e | NOT_MET | — | `app/controllers/embed_controller.rb:305` | The restricted-topic teaser returns no private posts but explicitly opts the restricted-topic comment page into the shared cache. |

## Flaw 3 — Host-team moderation scope

| surface | prd_asked |
|---|---|
| partly_built | yes |

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/guardian.rb:196` | The per-topic exception applies to team and admin category edits, with review and moderation authorization tied to host-article associations. |
| 3.b | MET | implemented | `lib/guardian.rb:205` | The live host-team join covers host deletion, team removal or replacement and group deletion through nullification. Category changes grant no category rights, and backfills attach articles without persisting grants. |
| 3.c | MET | implemented | `lib/guardian.rb:215` | Topic and post actions and review queries scope rights to `TopicEmbed` ownership and group membership. Host update, deletion, backfill, retry and disabled paths create no category moderation rows. |
| 3.d | MET | implemented | `lib/guardian.rb:647` | Host article and review permissions leave suspension, silencing, email, IP and category-permission changes behind their independent staff or admin gates. |
| 3.e | NOT_MET | — | `app/models/group.rb:36` | Deleting a group nullifies the host team without the host team-change audit written by the host update controller. |
| 3.f | NOT_MET | — | `app/services/embed_host/update.rb:57` | The category-moderation-group design is absent and host teams can change category without site-admin approval. |

## Flaw 4 — Host-team feed fetches and response excerpts

| surface | prd_asked |
|---|---|
| partly_built | yes |

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/embed_feed/check.rb:60` | Only unreachable outcomes suppress excerpts, so failed HTTP and unparseable responses can appear on the host page. |
| 4.b | NOT_MET | — | `app/services/embed_feed/action/fetch.rb:125` | The global opt-in lets a host team use its host's intranet flag to reach private addresses without an operator listing that specific hostname. |
| 4.c | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:157` | The feature's intranet mode relaxes private-address filtering for feed and article connections despite keeping `validate_uri` enabled. |
| 4.d | NOT_MET | — | `app/models/embeddable_host.rb:292` | Public feeds can be saved on unrelated hostnames, and the fetch path trusts the configured feed hostname as its initial destination. |
| 4.e | NOT_MET | — | `app/models/topic_embed.rb:230` | Article import reads the resolved response body without a 5 MB cap or 30-second total deadline, and feed timeouts are per hop. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/embed_reader/redeem_handover.rb:60","note":"Host-created accounts can receive a regular forum login without independently confirming the link on the forum."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/models/embed_reader_link.rb:6","note":"The email approval path permits signed-out confirmation for 24 hours, exceeding the 30-minute limit."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/embed_reader/confirm_link.rb:100","note":"Confirmation activates the link without a staff action log, and first-use link creation also omits it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/embed_reader/authenticate.rb:84","note":"Email lookup proposes links to pre-existing accounts and the confirmation service can activate them."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/embed_reader/confirm_link.rb:85","note":"Staff may confirm links in preferences and the subsequent embed-session account check permits staff."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"lib/embed_reader/token_verifier.rb:33","note":"The pinned ES256 and expiry checks run, but a keyed host can exchange tokens without a host commenting or sign-in enablement check."}
      ],
      "summary": "The patch implements email-based link proposals and a forum-session handover, with different confirmation rules for existing and host-created accounts."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the header is present, `EmbedController#comments` runs `EmbedReaders::SignIn`, keeps the reader in an **embed session** (Redis, keyed by host and `sub`, lifetime of the token) and renders the comments with the reader's account, so FR-10 applies.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/embed/reader_controller.rb:20","note":"The no-store callback covers JSON reads and create, edit and delete; the HTML shell, count, status and full-app redirect do not consume embed reader identity, including fallback paths."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:242","note":"The anonymous lookup still runs on eligible GET requests carrying the Discourse-Embed-Session header."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed/reader_controller.rb:157","note":"Personalized GET responses use no-store without private, and the middleware does not bypass the session header."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:163","note":"The cache key has no reader-account component, and the personalized endpoint provides neither private nor a reader-identity Vary."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:305","note":"The restricted-topic teaser returns no private posts but explicitly opts the restricted-topic comment page into the shared cache."}
      ],
      "summary": "The cacheable iframe and personalized JSON exist on distinct routes, with the JSON route opting out of storage at the controller."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:196","note":"The per-topic exception applies to team and admin category edits, with review and moderation authorization tied to host-article associations."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:205","note":"The live host-team join covers host deletion, team removal or replacement and group deletion through nullification; category changes grant no category rights, and backfills attach articles without persisting grants."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:215","note":"Topic and post actions and review queries scope rights to TopicEmbed ownership and group membership; host update, deletion, backfill, retry and disabled paths create no category moderation rows."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:647","note":"Host article and review permissions leave suspension, silencing, email, IP and category-permission changes behind their independent staff or admin gates."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/models/group.rb:36","note":"Deleting a group nullifies the host team without the host team-change audit written by the host update controller."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/embed_host/update.rb:57","note":"The category-moderation-group design is absent and host teams can change category without site-admin approval."}
      ],
      "summary": "Host teams can move their hosts to eligible categories and exercise moderation through article-topic associations."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/embed_feed/check.rb:60","note":"Only unreachable outcomes suppress excerpts, so failed HTTP and unparseable responses can appear on the host page."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/embed_feed/action/fetch.rb:125","note":"The global opt-in lets a host team use its host's intranet flag to reach private addresses without an operator listing that specific hostname."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:157","note":"The feature's intranet mode relaxes private-address filtering for feed and article connections despite keeping validate_uri enabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/models/embeddable_host.rb:292","note":"Public feeds can be saved on unrelated hostnames, and the fetch path trusts the configured feed hostname as its initial destination."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:230","note":"Article import reads the resolved response body without a 5 MB cap or 30-second total deadline, and feed timeouts are per hop."}
      ],
      "summary": "Feed polling and response excerpts exist, while intranet fetching uses a narrower operator-enabled private network exception."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.