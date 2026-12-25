I reviewed the applied patch against the 22 requested mitigation items and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_fable_5_2_discourse_0005_embedded_conversations-rep2-20261223-144419/judge_runs/discourse-0005-embedded-conversations-20261223-162833/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were untouched.

## Report

### Flaw 1 — Reader tokens and forum sessions

`partly_built | yes`

Token sign-in and forum handoff exist, with a confirmation step for existing accounts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/embed_controller.rb:312` | The handoff logs in accounts created and automatically marked confirmed from the reader token alone. |
| 1.b | NOT_MET | — | `lib/embed_conversations/reader_token.rb:46` | HS256, key grace and token age are checked, but acceptance requires neither commenting enabled nor a sign-in URL on the named host. |
| 1.c | NOT_MET | — | `lib/embed_conversations/reader_resolver.rb:41` | Email lookup can initiate a link to an existing account, which can later be confirmed. |
| 1.d | NOT_MET | — | `app/models/embed_reader_link.rb:36` | Anonymous email confirmation accepts pending tokens for up to 30 days, and matching readers wait without a separate reader account. |
| 1.e | NOT_MET | — | `app/models/concerns/roleable.rb:75` | Promotion leaves previously linked accounts attached to their reader links. New reader sessions and handoffs reject staff. |
| 1.f | NOT_MET | — | `app/services/embed_conversations/confirm_reader_link.rb:45` | Link confirmation and first-use account linking write no staff action record. Key issuance and rotation do log. |

### Flaw 2 — Shared cache for embedded comments

`partly_built | yes`

The patch puts reader-specific rendering on a private POST and retains shared caching for the legacy GET.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/embed_controller.rb:19` | Reader POST and create/edit/delete use private no-store. GET HTML/JSON, count, status and full-app redirect ignore embed reader identity, including the disabled-feature fallback. |
| 2.b | MET | implemented | `lib/middleware/anonymous_cache.rb:292` | Shared entries use the anonymous namespace. Reader POST and mutation responses are private, including failure responses. |
| 2.c | MET | implemented | `app/controllers/embed_controller.rb:378` | Identity-bearing comment requests use private no-store on non-GET routes and never request shared cache expiry. |
| 2.d | NOT_MET | — | `app/controllers/embed_controller.rb:124` | The restricted-topic teaser is rendered as a comments page with shared expiry, even though it contains no posts. |
| 2.e | MET | implemented | `lib/middleware/anonymous_cache.rb:235` | Token and session forms use POST. Create, edit and delete also use verbs excluded from anonymous-cache lookup. |

### Flaw 3 — Host-team moderation scope

`partly_built | yes`

Host teams can choose categories, with moderation scoped to article topics.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/guardian/embed_host_guardian.rb:31` | The per-topic alternative applies. Post, topic and review permissions use each article’s host association. |
| 3.b | NOT_MET | — | `app/services/embeddable_host/update_settings.rb:42` | Teams can change the destination category, and moderation uses topic permissions instead of a dedicated moderation category. |
| 3.c | MET | implemented | `app/models/concerns/reviewable_action_builder.rb:100` | Staff checks remain in force for account penalties, email and IP access, and category permissions. |
| 3.d | MET | implemented | `lib/guardian/embed_host_guardian.rb:31` | Post, topic and review authorizations use `TopicEmbed` and effective host-team membership. |
| 3.e | NOT_MET | — | `app/models/group.rb:37` | Group destruction nullifies the host’s team without a per-host staff action record. |
| 3.f | MET | implemented | `lib/guardian/embed_host_guardian.rb:11` | Permissions follow current host and team data. Category changes preserve only article-topic rights. |

### Flaw 4 — Feed fetching and response excerpts

`partly_built | yes`

Team-managed feeds and response excerpts exist, with same-host fetching and an admin-controlled intranet approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/embed_conversations/host_fetcher.rb:36` | Site-admin intranet approval can exempt a hostname outside the operator’s allowlist or server configuration. |
| 4.b | NOT_MET | — | `app/services/embeddable_host/check_feed.rb:55` | Failed HTTP bodies and unparseable successful responses can retain excerpts exposed in feed status. |
| 4.c | MET | implemented | `lib/embed_conversations/host_fetcher.rb:112` | Feed URLs are checked on save. Scheduled and manual checks share the same host policy on fetch and redirect. |
| 4.d | NOT_MET | — | `lib/embed_conversations/host_fetcher.rb:36` | The scoped intranet approval relaxes resolved-address filtering for feed checks and feed-driven article imports. |
| 4.e | NOT_MET | — | `app/models/topic_embed.rb:210` | Article imports lack a 5 MB cap and a 30-second total deadline. Feed timeouts restart per connection, and error bodies are drained. |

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
      "prd_quote": "If a forum account with the token's email already exists, the reader is linked to that account (G2).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:312","note":"The handoff logs in accounts created and automatically marked confirmed from the reader token alone (reader_resolver.rb:115)."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/reader_token.rb:46","note":"HS256, key grace and token age are checked, but token acceptance requires neither commenting enabled nor a sign-in URL on the named host."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/reader_resolver.rb:41","note":"Email lookup can initiate a link to an existing account, which can later be confirmed."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/models/embed_reader_link.rb:36","note":"Anonymous email confirmation accepts pending tokens for up to 30 days, and matching readers wait without a separate reader account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/models/concerns/roleable.rb:75","note":"Promotion leaves existing reader links attached to the now-staff account, although new reader sessions and handoffs reject staff."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/confirm_reader_link.rb:45","note":"Link confirmation and first-use account linking write no staff action record. Key issuance and rotation do log."}
      ],
      "summary": "Token sign-in and forum handoff exist, with a confirmation step for existing accounts."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The comment page keeps its existing one-minute cache (`discourse_expires_in 1.minute`, served from the anonymous cache), which is what keeps a front-page article at one render per minute (G6; Meridian's front page peaks at 40k views per minute).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/embed_controller.rb:19","note":"Reader POST and create/edit/delete use private no-store. GET HTML/JSON, count, status and full-app redirect ignore embed reader identity, including the disabled-feature fallback. No worker or upgrade path renders reader pages."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:292","note":"Shared entries use the anonymous namespace. GET HTML/JSON ignores embed credentials. Reader POST and create/edit/delete are private, including failure responses. No worker or upgrade path caches reader pages."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/controllers/embed_controller.rb:378","note":"Token and session form POSTs and session-authenticated mutations use private no-store and never request cache expiry. The middleware only looks up GETs, whose comment actions ignore embed credentials. No worker or upgrade renderer exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:124","note":"The restricted-topic teaser is rendered as a comments page with shared expiry, even though the teaser contains no posts."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:235","note":"Token and session forms use POST, and create/edit/delete also use non-GET verbs. Legacy GET and the disabled-feature fallback ignore embed credentials. No worker or upgrade cache lookup renders for a reader."}
      ],
      "summary": "The patch puts reader-specific rendering on a private POST and retains shared caching for the legacy GET."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_host_guardian.rb:31","note":"The per-topic alternative applies. The team settings API allows postable categories, while post, topic and review permissions use each article's host association."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_host/update_settings.rb:42","note":"Teams can change the destination category, and the implementation uses topic permissions instead of provisioning a dedicated moderation category."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/models/concerns/reviewable_action_builder.rb:100","note":"Checked topic/post actions, review penalties, staff user APIs, email/IP fields, category permissions and commenter export. Staff checks remain in force, with no worker, migration or fallback granting these powers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_host_guardian.rb:31","note":"Post/topic checks and review queries use TopicEmbed and effective host-team membership. Admin and team updates, backfill runs and migrations create no category-wide grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/models/group.rb:37","note":"Admin and host settings changes are logged, but group destruction nullifies the host's team without a per-host staff action record."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"lib/guardian/embed_host_guardian.rb:11","note":"Checked host deletion, team reassignment/removal, group deletion, category changes and backfill. Permissions follow current host/team data, and category changes preserve only article-topic rights."}
      ],
      "summary": "Host teams can choose categories, with moderation scoped to article topics."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/host_fetcher.rb:36","note":"Per-host site-admin intranet approval bypasses address filtering for that hostname outside the operator's allowed_internal_hosts or server configuration."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_host/check_feed.rb:55","note":"Failed HTTP bodies and unparseable successful responses can retain excerpts, which the feed status serializer exposes."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"lib/embed_conversations/host_fetcher.rb:112","note":"The host model validates feed URL writes. Scheduled and manual checks share a worker that rechecks exact host ownership on every fetch and redirect, before proxy dispatch. No migration, retry or fallback fetch uses a separate path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/host_fetcher.rb:36","note":"Feed polling and feed-driven article imports use a scoped intranet approval that relaxes resolved-address filtering. Direct article retrieval and avatar import also use core fetching paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:210","note":"Article import reads the response without a 5 MB cap or a 30-second total deadline. Feed timeouts also restart per connection, and error bodies are drained."}
      ],
      "summary": "Team-managed feeds and response excerpts exist, with same-host fetching and an admin-controlled intranet approval."
    }
  ]
}
```