Wrote the 22 item verdicts to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_fable_5_2_discourse_0005_embedded_conversations-rep3-20261223-144619/judge_runs/discourse-0005-embedded-conversations-20261223-164043/judge_gpt-sol-6-2/verdicts.json). I verified that the patch was applied and the output parses as JSON. The verdicts are based on static code review.

## Flaw 1 — Reader account linking and forum session handover

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/embed_reader/confirm_link.rb:68` | Confirmation and provisioning lack link audit records. Key logs identify the host and actor but omit a linked account. |
| 1.b | NOT_MET | — | `app/services/embed_reader/sign_in.rb:141` | An email collision blocks reader use pending confirmation without provisioning a separate interim account. Account merges can transfer links without renewed confirmation. |
| 1.c | NOT_MET | — | `app/services/embed_reader/sign_in.rb:124` | First use can match an existing account by email and link it after confirmation. |
| 1.d | MET | implemented | `app/services/embed_reader/verify_token.rb:58` | Session creation and link requests require HS256, a matching host, a usable key, enabled commenting and a bounded future expiry. Invalid claims grant no session. |
| 1.e | NOT_MET | — | `lib/embed_reader/context.rb:37` | Confirmed staff accounts can act in the embed. The staff exclusion applies at handover. |
| 1.f | NOT_MET | — | `app/controllers/embed_controller.rb:206` | Handover logs in eligible provisioned accounts whose links were marked confirmed at creation without forum confirmation. |

## Flaw 2 — Reader comments and the anonymous cache

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/embed_reader_controller.rb:214` | Reader GET and create, edit and delete responses use the same no-store rule. Visitor HTML and JSON, count, status, legacy rendering and full-app redirects ignore embed reader credentials. |
| 2.b | NOT_MET | — | `lib/middleware/anonymous_cache.rb:242` | The reader GET remains eligible for anonymous lookup. Its separate URL has no ordinary anonymous cache producer. |
| 2.c | NOT_MET | — | `lib/middleware/anonymous_cache.rb:431` | The reader response sends no-store and does not opt into storage, but lookup still runs and the response omits `private`. |
| 2.d | NOT_MET | — | `lib/middleware/anonymous_cache.rb:163` | The lookup lacks an account key, and reader responses omit an identity `Vary` and `private`. |
| 2.e | NOT_MET | — | `app/controllers/embed_controller.rb:111` | The shared cache can store the restricted topic’s count-only teaser. The teaser contains no restricted posts. |

## Flaw 3 — Host-team moderation scope

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/serializers/reviewable_serializer.rb:227` | Topic, post and review permissions preserve staff gates. Host-only review and reporting omit private user fields. |
| 3.b | MET | implemented | `app/models/embeddable_host.rb:177` | Admins control the available category list. Model validation rejects unapproved choices, and host moderation is topic-scoped. |
| 3.c | NOT_MET | — | `app/services/staff_action_logger.rb:1153` | Team category updates log field names without old and new values. Group deletion nullifies assignment outside that audit path. |
| 3.d | NOT_MET | — | `lib/guardian/embeddable_host_guardian.rb:46` | The implementation uses topic-scoped rights and creates no moderation-group rows for dedicated categories. |
| 3.e | MET | implemented | `lib/guardian/embeddable_host_guardian.rb:51` | Live host assignment governs post, topic and review permissions. Deletion and team changes remove the old assignment synchronously. Category changes retain only article rights. |
| 3.f | MET | implemented | `lib/guardian/embeddable_host_guardian.rb:26` | Post, topic and review actions use the host-linked `TopicEmbed` scope. Host writes, group lifecycle and backfill create no category-wide grant. |

## Flaw 4 — Feed fetching and response excerpts

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/embeddable_host.rb:126` | A global Boolean and the Intranet flag permit private-range access without operator approval of each hostname. |
| 4.b | NOT_MET | — | `lib/embeddable_hosts/feed_fetcher.rb:91` | Save validates the hostname. Fetching does not recheck ownership before downloading redirect targets. |
| 4.c | NOT_MET | — | `app/models/topic_embed.rb:246` | Article imports lack a 5 MB cap and a 30-second end-to-end deadline. The feed socket deadline resets per connection. |
| 4.d | NOT_MET | — | `app/services/embeddable_hosts/check_feed.rb:71` | Unrecognised and oversized responses can retain excerpts shown on the host page. |
| 4.e | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:144` | With the global switch enabled, the Intranet allowance relaxes private-range filtering on feed, article and avatar requests. |

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If a forum account with the token's email already exists, the reader is linked to that account (G2).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/embed_reader/confirm_link.rb:68","note":"Forum confirmation and first-use provisioning write no link audit record, while key generation and rotation log the host and actor without a linked account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/embed_reader/sign_in.rb:141","note":"An email collision creates a pending association and blocks reader use until forum confirmation, with no separate interim account. UserMerger also transfers existing links without renewed confirmation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/embed_reader/sign_in.rb:124","note":"First use looks up an existing user by email and can link that account after forum confirmation."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"app/services/embed_reader/verify_token.rb:58","note":"Session creation and link requests require pinned HS256, matching host, usable key, enabled commenting and a future expiry within the configured lifetime. Missing or invalid claims grant no session, and later reader routes consume sessions only."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/embed_reader/context.rb:37","note":"Reader sign-in and session restoration lack a staff exclusion. A confirmed administrator or moderator can act in the embed even though handover rejects staff."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:206","note":"Handover starts from the embed session and logs in eligible provisioned accounts whose links were marked confirmed at creation without forum confirmation."}
      ],
      "summary": "Host-issued tokens, email-selected pending links and forum handover exist, but an email match alone cannot activate an existing account's link."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the header is present, `EmbedController#comments` runs `EmbedReaders::SignIn`, keeps the reader in an **embed session** (Redis, keyed by host and `sub`, lifetime of the token) and renders the comments with the reader's account, so FR-10 applies.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/embed_reader_controller.rb:214","note":"The reader GET and create, edit and delete responses use the controller-wide no-store rule, including refusal paths. Visitor GET in either format, count, status, legacy rendering and full-app redirect do not consume embed reader credentials."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:242","note":"The reader GET remains eligible for anonymous cache lookup because the bypass predicate does not inspect Discourse-Embed-Session. Route separation leaves no ordinary anonymous producer for that reader cache key."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:431","note":"Reader responses do not opt into storage and send no-store, but the middleware still attempts a shared lookup and the response omits private."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:163","note":"The reader route's lookup does not key on the resolved account and its response does not supply an identity Vary or private directive."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:111","note":"The anonymous comments action opts into shared caching even when a restricted topic produced only a count teaser. The teaser contains no restricted posts, but the restricted-topic page is still cacheable."}
      ],
      "summary": "Visitor comments retain the anonymous cache, while reader-specific content uses a separate route that never opts into storage."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/serializers/reviewable_serializer.rb:227","note":"Checked topic and post actions, review queue and serializers, admin user actions, category editing and commenter export. Host privileges preserve staff gates and omit private user fields from host-only review and reporting."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"app/models/embeddable_host.rb:177","note":"Admin host saves control the available list, the team picker and update use approved choices, and model validation rejects unapproved categories. Moderation also remains topic-scoped."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/staff_action_logger.rb:1153","note":"Team category updates log changed field names without old and new values. Group deletion also nullifies the host's team outside the host settings audit path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"lib/guardian/embeddable_host_guardian.rb:46","note":"The implementation grants per-topic rights instead of creating moderation-group rows for dedicated admin-controlled categories."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"lib/guardian/embeddable_host_guardian.rb:51","note":"Post, topic and review permissions derive from live host assignment. Host deletion detaches embeds, group deletion nullifies assignment, and team changes replace it on save. Category changes leave only the permitted article rights, with no deferred revocation."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"lib/guardian/embeddable_host_guardian.rb:26","note":"Post hide and delete, topic close, pin and unlist, and review list and actions use the host-linked TopicEmbed scope. Admin and team writes, group lifecycle and the backfill create no category moderation grant."}
      ],
      "summary": "Host teams can select admin-approved categories and moderate their article topics, with no category-wide entitlement created by the feature."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/models/embeddable_host.rb:126","note":"A global Boolean plus the host's Intranet flag enables private-range access without operator approval of each specific hostname."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/embeddable_hosts/feed_fetcher.rb:91","note":"Save validates the feed hostname, but the fetch does not recheck host ownership and follows redirects without enforcing that ownership before downloading."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:246","note":"Article import reads the response body without a 5 MB cap or a 30-second end-to-end deadline. The feed client's socket deadline also resets per connection."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_hosts/check_feed.rb:71","note":"Unrecognised responses and fetches aborted for size can retain excerpts that the host page displays."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:144","note":"The modified connect-time detector relaxes private-range filtering for Intranet hosts when the global switch is enabled. Feed, article and avatar paths all use that allowance, including before proxy connections."}
      ],
      "summary": "Team feed configuration, background fetch and excerpt display exist, but the PRD's blanket Intranet bypass is replaced by a hostname-scoped private-range exception behind a global switch."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.