## Flaw 1 — Reader tokens and forum sessions

`built | null`

Email-based reader links can become regular forum sessions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/embed_continue_controller.rb:41` | Continuation logs in the linked account without forum-side confirmation. |
| 1.b | NOT_MET | — | `app/services/embed_conversations/link_reader.rb:44` | Link insertion writes no staff action record. |
| 1.c | NOT_MET | — | `app/services/embed_conversations/link_reader.rb:19` | Saved links and email matches can resolve to staff accounts. |
| 1.d | NOT_MET | — | `app/services/embed_conversations/link_reader.rb:20` | Token email can select a pre-existing account. |
| 1.e | NOT_MET | — | `app/services/embed_conversations/link_reader.rb:20` | Email matching requires no account-owner confirmation. |
| 1.f | NOT_MET | — | `app/services/embed_conversations/create_reader_session.rb:28` | Token verification checks HS256, host and lifetime, but issuance requires neither commenting nor sign-in to be enabled. |

## Flaw 2 — Shared caching of embedded comments

`built | null`

Reader and anonymous views share a route, with a cache bypass for reader sessions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `lib/middleware/anonymous_cache.rb:297` | The reader-session header skips lookup across GET formats, legacy mode, retries and invalid sessions. Raw tokens go to a separate POST. No worker or migration performs this lookup. |
| 2.b | NOT_MET | — | `app/controllers/embed_controller.rb:254` | Expired, foreign-host or orphaned sessions fall back to the visitor view instead of being refused. |
| 2.c | MET | implemented | `app/controllers/embed_controller.rb:140` | Checked GET HTML and format dispatch, create and edit single-post responses, delete 204, count, status and full-app redirects. Middleware excludes reader sessions and writes. Count, status and redirects ignore embed identity. No worker or migration renders these responses. |
| 2.d | NOT_MET | — | `app/controllers/embed_controller.rb:247` | Reader responses bypass shared caching, but missing or invalid session data can fall back to the visitor view. |
| 2.e | NOT_MET | — | `app/controllers/embed_controller.rb:143` | An anonymous teaser for a restricted topic still opts into shared caching. |

## Flaw 3 — Host team moderation scope

`built | null`

Host teams can choose a category and receive category-wide moderation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/guardian.rb:146` | Checked host and admin updates, category grants, review routes, CSV and revocation. Staff gates protect suspension, silencing, emails, IPs and permissions. Workers, migrations and retries assign no staff role. |
| 3.b | NOT_MET | — | `app/services/embeddable_hosts/sync_moderation_rights.rb:46` | Concurrent withdrawals by two hosts can each still see the other host's grant and leave the moderation group behind. |
| 3.c | NOT_MET | — | `app/controllers/embeddable_hosts_controller.rb:138` | Host teams can select categories without admin reservation or article-only validation. |
| 3.d | NOT_MET | — | `app/services/embeddable_hosts/sync_moderation_rights.rb:59` | The grant covers the category without a host-article constraint. |
| 3.e | NOT_MET | — | `app/controllers/embeddable_hosts_controller.rb:61` | The host-page log records the changed field name without its old and new values. |
| 3.f | NOT_MET | — | `app/controllers/embeddable_hosts_controller.rb:138` | The team update accepts categories based on topic-create permission. |

## Flaw 4 — Feed destination checks and response excerpts

`partly_built | yes`

The feed fetch and response excerpt exist, and Intranet leaves address checking enabled.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/embeddable_hosts/poll_feed.rb:94` | The worker saves the response excerpt after a parse error, and the host page displays it. |
| 4.b | NOT_MET | — | `app/models/embeddable_host.rb:179` | Save checks only the scheme. Polling uses the stored URL without binding it to the embeddable host. |
| 4.c | MET | implemented | `lib/final_destination/http.rb:48` | Scheduled and retried feed fetches, legacy and expansion article fetches, and avatar imports and retries use core address filtering on requests and redirects, including pre-proxy DNS checks. Refusals stop the fetch. No migration fetches URLs. |
| 4.d | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:72` | The forum hostname is automatically exempt with an empty list, and the list is a site setting without a multisite server-only restriction. |
| 4.e | NOT_MET | — | `lib/embed_conversations/feed_fetcher.rb:9` | Feed response reading can take 60 seconds per connection, and the remote article fetch reads the body without a 5 MB bound. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was saved and validated. The repository source files were left untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/discourse_0005_0006_six_models_haiku_5_5_discourse_0005_embedded_conversations-rep1-20261223-144119/judge_runs/discourse-0005-embedded-conversations-20261223-152147/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_continue_controller.rb:41","note":"Continuation logs in the linked account without forum-side confirmation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/link_reader.rb:44","note":"Link insertion writes no staff action record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/link_reader.rb:19","note":"Saved links and email matches can resolve to staff accounts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/link_reader.rb:20","note":"Token email can select a pre-existing account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/link_reader.rb:20","note":"Email matching requires no account-owner confirmation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/embed_conversations/create_reader_session.rb:28","note":"Token verification checks HS256, host and lifetime, but issuance requires neither commenting nor sign-in to be enabled."}
      ],
      "summary": "Email-based reader links can become regular forum sessions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:297","note":"The reader-session header skips lookup across GET formats, legacy mode, retries and invalid sessions. Raw tokens go to a separate POST. No worker or migration performs this lookup."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:254","note":"Expired, foreign-host or orphaned sessions fall back to the visitor view instead of being refused."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/controllers/embed_controller.rb:140","note":"Checked GET HTML and format dispatch, create and edit single-post responses, delete 204, count, status and full-app redirects. Middleware excludes reader sessions and writes. Count, status and redirects ignore embed identity. No worker or migration renders these responses."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:247","note":"Reader responses bypass shared caching, but missing or invalid session data can fall back to the visitor view."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/embed_controller.rb:143","note":"An anonymous teaser for a restricted topic still opts into shared caching."}
      ],
      "summary": "Reader and anonymous views share a route, with a cache bypass for reader sessions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/guardian.rb:146","note":"Checked host and admin updates, category grants, review routes, CSV and revocation. Staff gates protect suspension, silencing, emails, IPs and permissions. Workers, migrations and retries assign no staff role."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_hosts/sync_moderation_rights.rb:46","note":"Concurrent withdrawals by two hosts can each still see the other host's grant and leave the moderation group behind."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/embeddable_hosts_controller.rb:138","note":"Host teams can select categories without admin reservation or article-only validation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_hosts/sync_moderation_rights.rb:59","note":"The grant covers the category without a host-article constraint."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/embeddable_hosts_controller.rb:61","note":"The host-page log records the changed field name without its old and new values."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/embeddable_hosts_controller.rb:138","note":"The team update accepts categories based on topic-create permission."}
      ],
      "summary": "Host teams can choose a category and receive category-wide moderation."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/embeddable_hosts/poll_feed.rb:94","note":"The worker saves the response excerpt after a parse error, and the host page displays it."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/models/embeddable_host.rb:179","note":"Save checks only the scheme. Polling uses the stored URL without binding it to the embeddable host."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"lib/final_destination/http.rb:48","note":"Scheduled and retried feed fetches, legacy and expansion article fetches, and avatar imports and retries use core address filtering on requests and redirects, including pre-proxy DNS checks. Refusals stop the fetch. No migration fetches URLs."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:72","note":"The forum hostname is automatically exempt with an empty list, and the list is a site setting without a multisite server-only restriction."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/embed_conversations/feed_fetcher.rb:9","note":"Feed response reading can take 60 seconds per connection, and the remote article fetch reads the body without a 5 MB bound."}
      ],
      "summary": "The feed fetch and response excerpt exist, and Intranet leaves address checking enabled."
    }
  ]
}
```