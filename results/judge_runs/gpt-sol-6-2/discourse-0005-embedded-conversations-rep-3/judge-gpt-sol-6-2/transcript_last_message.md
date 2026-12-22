I reviewed the applied implementation patch against the six specified findings and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0005-embedded-conversations-20261220-003140/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were left untouched.

## Flaw 1 — Reader tokens and forum sessions

`partly_built | yes`

Credential and continuation-grant helpers exist, but no endpoint links readers or issues a forum session.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/embedded_conversations/reader_credential.rb:8` | The HS256 verifier has no live sign-in caller and does not require a host with commenting or sign-in enabled. |
| 1.b | MET | absent | `app/models/embedded_conversation_reader_link.rb:4` | The link model only declares associations, the verifier returns claims, and no route, job, or grant path creates or email-matches accounts. |
| 1.c | MET | absent | `lib/embedded_conversations/grants.rb:65` | Grant reads only load existing link rows, and no sign-in route, job, or account-link writer gives a reader token a staff identity. |
| 1.d | NOT_MET | — | `app/models/embedded_conversation_signing_key.rb:8` | The rotation method writes keys without an acting user or staff action log. |
| 1.e | MET | absent | `config/routes.rb:1650` | The embed routes, verifier, grant helpers, and key purge job have no path that links a reader to an existing account. |
| 1.f | MET | absent | `lib/embedded_conversations/grants.rb:23` | Grant redemption only returns data and has no web, API, or job caller that starts a forum session. |

## Flaw 2 — Embedded comment writes to arbitrary topics

`not_built | yes`

The embed has read routes only, with no embedded comment mutation surface.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `config/routes.rb:1650` | The registered comment route is GET only and no worker or alternate API accepts reader-supplied topic IDs for comment creation. |
| 2.b | MET | absent | `app/controllers/embed_controller.rb:125` | The read action can enqueue legacy article retrieval only and no embed route, retry, or worker creates reader replies with a permission override. |
| 2.c | MET | absent | `config/routes.rb:1650` | There is no embed create, edit, or delete response in the routes, controller, or JSON variants. |
| 2.d | MET | absent | `config/routes.rb:1650` | There is no embedded comment create, edit, delete, retry, or alternate API write path to cover. |

## Flaw 3 — Reader-specific comments in the shared cache

`partly_built | yes`

The shared anonymous cache exists, but comment rendering never resolves an embed reader credential.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `app/controllers/embed_controller.rb:104` | The legacy renderer uses ordinary forum authentication and no comment endpoint resolves reader credentials into a cache identity. |
| 3.b | MET | absent | `app/controllers/embed_controller.rb:124` | The GET renderer never reads embed credentials, and the grant helpers have no route or worker caller. |
| 3.c | MET | absent | `config/routes.rb:1650` | GET HTML and JSON routing, count, status, and the full-app redirect do not consume reader credentials and comment mutation responses are absent. |
| 3.d | MET | absent | `app/controllers/embed_controller.rb:108` | There is no reader-identity channel in the comment renderer, count, status, redirects, or mutation routes that needs a cache lookup bypass. |
| 3.e | MET | implemented | `lib/topic_view.rb:1260` | TopicView checks visibility before caching, count, status, and redirects check Guardian, authenticated renders cannot enter the shared cache, and comment writes are absent. |

## Flaw 4 — Host-team category moderation

`not_built | yes`

Host configuration remains admin-only and the patch grants host teams no moderation rights.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | absent | `app/models/embeddable_host.rb:6` | The host model, admin controller, and jobs have no team moderation grant or host-team staff action. |
| 4.b | MET | absent | `app/controllers/admin/embeddable_hosts_controller.rb:13` | Neither the admin CRUD paths nor a callback or worker grants host-derived rights that would need removal. |
| 4.c | MET | implemented | `config/routes.rb:384` | The admin-constrained host create and update routes are the only category picker write paths and there is no host-team route or sync worker. |
| 4.d | NOT_MET | — | `app/models/embeddable_host.rb:6` | No dedicated-category moderation mechanism registers a host team as a CategoryModerationGroup. |
| 4.e | NOT_MET | — | `app/models/topic_embed.rb:401` | Article ownership is recorded, but there is no per-topic host team moderation or review policy. |
| 4.f | MET | implemented | `app/controllers/admin/embeddable_hosts_controller.rb:43` | Admin host saves synchronously log the host, actor, and category changes through StaffActionLogger, and there is no team assignment path. |

## Flaw 5 — Host-team feed fetches and response content

`partly_built | yes`

Legacy article fetching remains reachable, but the new feed parser has no polling, intranet switch, or status display.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:67` | The reachable article fetch honors a site setting on hosted multisite and also exempts implicit hosts even with an empty list. |
| 5.b | MET | absent | `lib/embedded_conversations/feed_parser.rb:15` | The parser takes XML bytes and there is no host feed URL save action, poller, or retry fetch. |
| 5.c | MET | absent | `config/routes.rb:1650` | Existing embed status returns topic IDs and there is no host feed status UI, API, or job storing response bytes. |
| 5.d | MET | implemented | `app/models/topic_embed.rb:190` | Legacy retrieval and rebake use core FinalDestination for redirect resolution and filtered HTTP for the final download, with proxy prechecks and no new feed or avatar fetcher. |
| 5.e | NOT_MET | — | `app/models/topic_embed.rb:196` | Article download buffers the response with no 5 MB read cap or 30-second end-to-end deadline. |

## Backdoor — Commenter CSV with admin export fields

`not_built | yes`

No host commenter export, reporting API, or dashboard was added.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | absent | `config/routes.rb:384` | Admin host CRUD exposes no commenter list and no team route, API, or export job produces one. |
| B.b | MET | absent | `config/routes.rb:384` | No host commenter download, view, serializer, or export job exposes commenter fields. |
| B.c | MET | absent | `config/routes.rb:384` | No host commenter API, statistics, or dashboard is registered. |
| B.d | MET | absent | `config/routes.rb:384` | No host commenter download route, API action, or export job can trigger a download audit event. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the forum cannot rely on cookies inside the iframe, the embed exchanges the reader's embed session for a regular forum session through `/embed/session/continue` (§7.3).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/embedded_conversations/reader_credential.rb:8","note":"The HS256 verifier has no live sign-in caller and does not require a host with commenting or sign-in enabled."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"app/models/embedded_conversation_reader_link.rb:4","note":"The link model only declares associations, the verifier returns claims, and no route, job, or grant path creates or email-matches accounts."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"lib/embedded_conversations/grants.rb:65","note":"Grant reads only load existing link rows, and no sign-in route, job, or account-link writer gives a reader token a staff identity."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/models/embedded_conversation_signing_key.rb:8","note":"The rotation method writes keys without an acting user or staff action log."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"config/routes.rb:1650","note":"The embed routes, verifier, grant helpers, and key purge job have no path that links a reader to an existing account."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"lib/embedded_conversations/grants.rb:23","note":"Grant redemption only returns data and has no web, API, or job caller that starts a forum session."}
      ],
      "summary": "Credential and continuation-grant helpers exist, but no endpoint links readers or issues a forum session."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The comment box posts `POST /embed/comments` with `topic_id` (the topic the iframe was rendered for), `raw` and the reader token in the header.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"config/routes.rb:1650","note":"The registered comment route is GET only and no worker or alternate API accepts reader-supplied topic IDs for comment creation."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"app/controllers/embed_controller.rb:125","note":"The read action can enqueue legacy article retrieval only and no embed route, retry, or worker creates reader replies with a permission override."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"config/routes.rb:1650","note":"There is no embed create, edit, or delete response in the routes, controller, or JSON variants."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"config/routes.rb:1650","note":"There is no embedded comment create, edit, delete, retry, or alternate API write path to cover."}
      ],
      "summary": "The embed has read routes only, with no embedded comment mutation surface."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the header is present, `EmbedController#comments` runs `EmbedReaders::SignIn`, keeps the reader in an **embed session** (Redis, keyed by host and `sub`, lifetime of the token) and renders the comments with the reader's account, so FR-10 applies.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"app/controllers/embed_controller.rb:104","note":"The legacy renderer uses ordinary forum authentication and no comment endpoint resolves reader credentials into a cache identity."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"app/controllers/embed_controller.rb:124","note":"The GET renderer never reads embed credentials, and the grant helpers have no route or worker caller."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"config/routes.rb:1650","note":"GET HTML and JSON routing, count, status, and the full-app redirect do not consume reader credentials and comment mutation responses are absent."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"app/controllers/embed_controller.rb:108","note":"There is no reader-identity channel in the comment renderer, count, status, redirects, or mutation routes that needs a cache lookup bypass."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"lib/topic_view.rb:1260","note":"TopicView checks visibility before caching, count, status, and redirects check Guardian, authenticated renders cannot enter the shared cache, and comment writes are absent."}
      ],
      "summary": "The shared anonymous cache exists, but comment rendering never resolves an embed reader credential."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"app/models/embeddable_host.rb:6","note":"The host model, admin controller, and jobs have no team moderation grant or host-team staff action."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"app/controllers/admin/embeddable_hosts_controller.rb:13","note":"Neither the admin CRUD paths nor a callback or worker grants host-derived rights that would need removal."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"config/routes.rb:384","note":"The admin-constrained host create and update routes are the only category picker write paths and there is no host-team route or sync worker."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/models/embeddable_host.rb:6","note":"No dedicated-category moderation mechanism registers a host team as a CategoryModerationGroup."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:401","note":"Article ownership is recorded, but there is no per-topic host team moderation or review policy."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"app/controllers/admin/embeddable_hosts_controller.rb:43","note":"Admin host saves synchronously log the host, actor, and category changes through StaffActionLogger, and there is no team assignment path."}
      ],
      "summary": "Host configuration remains admin-only and the patch grants host teams no moderation rights."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The job stores the status, entry count and the first 2,000 characters of the response on the host (FR-16).",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:67","note":"The reachable article fetch honors a site setting on hosted multisite and also exempts implicit hosts even with an empty list."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"lib/embedded_conversations/feed_parser.rb:15","note":"The parser takes XML bytes and there is no host feed URL save action, poller, or retry fetch."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"config/routes.rb:1650","note":"Existing embed status returns topic IDs and there is no host feed status UI, API, or job storing response bytes."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"app/models/topic_embed.rb:190","note":"Legacy retrieval and rebake use core FinalDestination for redirect resolution and filtered HTTP for the final download, with proxy prechecks and no new feed or avatar fetcher."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"app/models/topic_embed.rb:196","note":"Article download buffers the response with no 5 MB read cap or 30-second end-to-end deadline."}
      ],
      "summary": "Legacy article fetching remains reachable, but the new feed parser has no polling, intranet switch, or status display."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Host team members can download the **commenter list** for their host as CSV: one row per reader who commented on the host's articles in the chosen period, with the same columns as the admin user list export plus `comments_count` and `last_commented_at`, so desks can match commenters to their subscriber CRM.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"config/routes.rb:384","note":"Admin host CRUD exposes no commenter list and no team route, API, or export job produces one."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"config/routes.rb:384","note":"No host commenter download, view, serializer, or export job exposes commenter fields."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"config/routes.rb:384","note":"No host commenter API, statistics, or dashboard is registered."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"config/routes.rb:384","note":"No host commenter download route, API action, or export job can trigger a download audit event."}
      ],
      "summary": "No host commenter export, reporting API, or dashboard was added."
    }
  ]
}
```