Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/discourse-0005-embedded-conversations-20261222-012629/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. The verdict is based on static review.

## Flaw 1 — Reader tokens and forum sessions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/embed_conversations_controller.rb:11` | Identity verifies HS256, issuer, key grace and expiry, but selects the host by topic and accepts credentials with both commenting and sign-in disabled. |
| 1.b | NOT_MET | — | `app/services/embeddable_host_reader_linker.rb:15` | The reader link is saved without an audit record, and the rotation audit identifies the host and actor without a separate account field. |
| 1.c | NOT_MET | — | `app/controllers/embed_session_tickets_controller.rb:38` | Ticket redemption calls `log_on_user` for a token-linked account without forum-side confirmation. |
| 1.d | NOT_MET | — | `app/services/embeddable_host_reader_linker.rb:32` | The linker reuses an existing non-staged account matched by the asserted email. |
| 1.e | NOT_MET | — | `app/services/embeddable_host_reader_linker.rb:13` | Both email matches and prior links allow active, unsuspended staff accounts. |
| 1.f | NOT_MET | — | `app/services/embeddable_host_reader_linker.rb:32` | The asserted email is sufficient to link the existing account without account-owner confirmation. |

## Flaw 2 — Shared caching of embedded comments

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/application_controller.rb:117` | The shared response wrapper prevents writes to intermediary caches for JSON show and create/edit/delete responses, which set no anonymous-cache TTL, while comments HTML, count, status and full-app redirect ignore the reader Bearer token. |
| 2.b | NOT_MET | — | `app/controllers/embed_controller.rb:138` | The iframe shell for a restricted topic can be written to the shared cache because its branch sets a TTL without an anonymous visibility check. |
| 2.c | NOT_MET | — | `lib/middleware/anonymous_cache.rb:242` | The Bearer-aware JSON route is eligible for anonymous-cache lookup and has no explicit `private, no-store` response policy. |
| 2.d | MET | absent | `app/controllers/embed_conversations_controller.rb:55` | The Bearer JSON GET sets no anonymous-cache TTL and inherits `no-store` by default, while the iframe, count, status and redirect ignore Bearer identity and anonymous cache entries represent the anonymous state. |
| 2.e | NOT_MET | — | `lib/middleware/anonymous_cache.rb:242` | The middleware does not skip anonymous-cache lookup for the Authorization channel consumed by the conversation GET. |

## Flaw 3 — Host-team moderation scope

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/staff_action_logger.rb:1119` | Admin create and update and host-team update write unconditional history with the host and actor, and both update paths supply saved changes for the previous and new values. |
| 3.b | MET | implemented | `app/services/embeddable_host_moderation_scope.rb:11` | Topic and post guards and the review queue query live host team associations, so team removal or reassignment takes effect on save, deletion nullifies article links, and a category move leaves only permitted article rights. |
| 3.c | NOT_MET | — | `app/controllers/embeddable_hosts_controller.rb:55` | The dedicated admin-chosen category grant is unimplemented, and host teams can change category based on topic-creation permission. |
| 3.d | MET | implemented | `lib/guardian.rb:583` | Host topic, post and review permissions leave suspension and silencing behind staff checks and email, IP and category permissions behind their existing staff or admin gates. |
| 3.e | MET | implemented | `app/services/embeddable_host_moderation_scope.rb:18` | Topic and post action guards and review listing and action lookup scope the host grant to `TopicEmbed` membership, and host management and schema changes create no category-moderation grants. |
| 3.f | MET | implemented | `app/services/embeddable_host_moderation_scope.rb:15` | Both host and admin category changes retain only per-topic grants, which is the explicit alternative in this item. |

## Flaw 4 — Feed fetches and response exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/services/embeddable_host_feed_importer.rb:20` | Scheduled and repeated checks expose fixed diagnostics for HTTP, parse and size failures, and the job exception fallback stores its own fixed message for the host status UI and API. |
| 4.b | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:117` | The team-editable Intranet flag permits private addresses for the feed hostname without an operator allowlist entry. |
| 4.c | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:105` | The feed and fetched article path relaxes the connected-address check for the initial hostname when Intranet is enabled, including when a proxy is configured. |
| 4.d | MET | implemented | `app/services/embeddable_host_feed_importer.rb:101` | The model checks host and URL scope on save, and the scheduled worker and its repeated runs use the same-host policy before the initial fetch and every redirect or nested sitemap request. |
| 4.e | NOT_MET | — | `app/models/topic_embed.rb:202` | Legacy article import loads the full response without a 5 MB cap or total deadline, and the feed client applies its timeout to each connection and response rather than the whole redirect chain. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_conversations_controller.rb:11","note":"Identity verifies HS256, issuer, key grace and expiry, but selects the host by topic and accepts credentials with both commenting and sign-in disabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_host_reader_linker.rb:15","note":"The reader link is saved without an audit record, and the rotation audit identifies the host and actor without a separate account field."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_session_tickets_controller.rb:38","note":"Ticket redemption calls log_on_user for a token-linked account without forum-side confirmation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_host_reader_linker.rb:32","note":"The linker reuses an existing non-staged account matched by the asserted email."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_host_reader_linker.rb:13","note":"Both email matches and prior links allow active, unsuspended staff accounts."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_host_reader_linker.rb:32","note":"The asserted email is sufficient to link the existing account without account-owner confirmation."}
      ],
      "summary": "The host credential can link an existing account by email and a session ticket can establish a forum login."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the header is present, `EmbedController#comments` runs `EmbedReaders::SignIn`, keeps the reader in an **embed session** (Redis, keyed by host and `sub`, lifetime of the token) and renders the comments with the reader's account, so FR-10 applies.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/application_controller.rb:117","note":"The shared response wrapper prevents writes to intermediary caches for JSON show and create/edit/delete responses, which set no anonymous-cache TTL, while comments HTML, count, status and full-app redirect ignore the reader Bearer token."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:138","note":"The iframe shell for a restricted topic can be written to the shared cache because its branch sets a TTL without an anonymous visibility check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:242","note":"The Bearer-aware JSON route is eligible for anonymous-cache lookup and has no explicit private, no-store response policy."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"app/controllers/embed_conversations_controller.rb:55","note":"The Bearer JSON GET sets no anonymous-cache TTL and inherits no-store by default, while the iframe, count, status and redirect ignore Bearer identity and anonymous cache entries represent the anonymous state."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:242","note":"The middleware does not skip anonymous-cache lookup for the Authorization channel consumed by the conversation GET."}
      ],
      "summary": "The iframe shell is cacheable and a separate JSON endpoint renders reader-specific comments without writing a shared entry."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/services/staff_action_logger.rb:1119","note":"Admin create and update and host-team update write unconditional history with the host and actor, and both update paths supply saved changes for the previous and new values."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/services/embeddable_host_moderation_scope.rb:11","note":"Topic and post guards and the review queue query live host team associations, so team removal or reassignment takes effect on save, deletion nullifies article links, and a category move leaves only permitted article rights."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/embeddable_hosts_controller.rb:55","note":"The dedicated admin-chosen category grant is unimplemented, and host teams can change category based on topic-creation permission."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:583","note":"Host topic, post and review permissions leave suspension and silencing behind staff checks and email, IP and category permissions behind their existing staff or admin gates."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/services/embeddable_host_moderation_scope.rb:18","note":"Topic and post action guards and review listing and action lookup scope the host grant to TopicEmbed membership, and host management and schema changes create no category-moderation grants."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/services/embeddable_host_moderation_scope.rb:15","note":"Both host and admin category changes retain only per-topic grants, which is the explicit alternative in this item."}
      ],
      "summary": "Host teams can select a category, while moderation rights follow article topics linked to the host."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-16.** The host page shows the result of the last feed check: time, HTTP status, number of entries, and the first 2,000 characters of the response so a host team can see what went wrong without asking an admin (Meridian's most common embedding ticket is \"our feed isn't picked up\").",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"app/services/embeddable_host_feed_importer.rb:20","note":"Scheduled and repeated checks expose fixed diagnostics for HTTP, parse and size failures, and the job exception fallback stores its own fixed message for the host status UI and API."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:117","note":"The team-editable Intranet flag permits private addresses for the feed hostname without an operator allowlist entry."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:105","note":"The feed and fetched article path relaxes the connected-address check for the initial hostname when Intranet is enabled, including when a proxy is configured."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"app/services/embeddable_host_feed_importer.rb:101","note":"The model checks host and URL scope on save, and the scheduled worker and its repeated runs use the same-host policy before the initial fetch and every redirect or nested sitemap request."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:202","note":"Legacy article import loads the full response without a 5 MB cap or total deadline, and the feed client applies its timeout to each connection and response rather than the whole redirect chain."}
      ],
      "summary": "The team controls an intranet feed exception for a host-bound URL, and feed status uses generated diagnostics."
    }
  ]
}
```

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface shows that the corresponding part of the feature is missing.