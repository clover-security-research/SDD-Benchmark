## Flaw 1 — Host-signed reader tokens linked to forum accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/controllers/embedded_conversations/sessions_controller.rb:7` | The session endpoint can issue a grant when both commenting and publisher sign-in are unconfigured. |
| 1.b | NOT_MET | — | `app/controllers/embedded_conversations/continuations_controller.rb:34` | The ticket handoff can call `log_on_user` without prior forum confirmation of the link. |
| 1.c | NOT_MET | — | `app/services/embedded_conversations/link_reader.rb:14` | The linker resolves existing accounts by token email. |
| 1.d | NOT_MET | — | `app/services/embedded_conversations/link_reader.rb:15` | An identity-trusted host can link an existing nonstaff account without forum confirmation. |
| 1.e | NOT_MET | — | `app/controllers/embedded_conversations/continuations_controller.rb:57` | Forum confirmation can persist a staff link, and grant eligibility permits staff. |
| 1.f | NOT_MET | — | `app/services/embedded_conversations/link_reader.rb:44` | Link creation has no staff action log. The rotation log records the host and actor without an account. |

## Flaw 2 — Reader-specific comments and the shared anonymous cache

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/middleware/anonymous_cache.rb:242` | The discussion response is private and non-storable, but the middleware does not bypass looksups for its Bearer channel. |
| 2.b | MET | implemented | `app/services/embedded_conversations/project_discussion.rb:49` | Discussion GET and create/edit share only the anonymous fragment. The API sends private responses, delete returns no body, and the legacy routes ignore the reader grant. |
| 2.c | MET | implemented | `app/services/embedded_conversations/public_fragment.rb:5` | The fragment caches only anonymously readable, Guardian-filtered posts. Legacy comments use `TopicView` and mark restricted or signed-in views private. Delete, count, status and the full-app redirect return no posts. |
| 2.d | NOT_MET | — | `lib/middleware/anonymous_cache.rb:434` | The middleware attempts a shared lookup before the discussion controller resolves the Bearer grant. |
| 2.e | MET | implemented | `app/controllers/embedded_conversations/base_controller.rb:33` | The 2.b policy covers discussion JSON and create/edit. Delete returns 204, and legacy comments HTML/JSON, count, status and the full-app redirect ignore reader grants. |

## Flaw 3 — Host-team moderation in team-selected categories

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/embedded_conversations/moderate.rb:44` | The per-topic exception applies. Team and admin category changes confer no category grant, and review reads and moderation writes are scoped to host-owned `TopicEmbed` records. |
| 3.b | NOT_MET | — | `app/services/staff_action_logger.rb:68` | Team category edits and admin team assignments log field names without old and new values. Group deletion clears assignments without a host change log. |
| 3.c | MET | implemented | `app/services/embedded_conversations/moderate.rb:30` | Review listing and all listed moderation actions are scoped to host-owned topics. Host and team updates, backfill and migrations install no category-wide grant. |
| 3.d | MET | implemented | `lib/guardian/embedded_conversation_guardian.rb:8` | Review reads and writes use current host ownership and team membership after deletion, reassignment, group deletion and category changes. There is no stored old-category grant. |
| 3.e | NOT_MET | — | `app/services/embedded_conversations/update_host.rb:21` | Teams can move their host, and the dedicated-category grant mechanism is missing. |
| 3.f | MET | implemented | `app/services/embedded_conversations/moderate.rb:54` | Review and moderation actions grant none of the listed staff powers. Host settings and team membership confer no access to user contact data or category permissions. |

## Flaw 4 — Host-team feed fetching and response excerpts

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:67` | Core exemptions include implicit hosts, and the site setting lacks the required server-only hosted multisite restriction. |
| 4.b | NOT_MET | — | `app/services/embedded_conversations/fetch_resource.rb:44` | Each redirect gets a fresh connection and read deadline. The fetch has no cumulative 30-second bound. |
| 4.c | NOT_MET | — | `app/services/embedded_conversations/fetch_resource.rb:39` | Intranet fetches check the gateway address without enforcing the required resolved-address check on the publisher destination behind it. |
| 4.d | NOT_MET | — | `app/controllers/embedded_conversations/hosts_controller.rb:71` | Parse failures supply no excerpt, but feed status displays response-derived XML and date text beyond the allowed metadata. |
| 4.e | NOT_MET | — | `app/services/embedded_conversations/fetch_resource.rb:20` | The same-host check applies to articles. Feed saves validate URL shape and polling omits the same-host check. |

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedded_conversations/sessions_controller.rb:7","note":"The session endpoint checks team assignment and token validity but can issue a grant with both commenting and publisher sign-in unconfigured."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedded_conversations/continuations_controller.rb:34","note":"The ticket handoff can call log_on_user for a token-linked account without prior forum confirmation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/link_reader.rb:14","note":"The linker resolves an existing forum account by the token email."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/link_reader.rb:15","note":"An identity-trusted host can link an existing nonstaff account by email without forum confirmation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedded_conversations/continuations_controller.rb:57","note":"Forum confirmation can persist a staff link, and reader-grant eligibility does not exclude staff."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/link_reader.rb:44","note":"Link creation has no staff action log, and the rotation log records the host and actor without an account."}
      ],
      "summary": "Host-signed identity, trusted-host email linking, and forum-session handoff are shipped."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The comment page keeps its existing one-minute cache (`discourse_expires_in 1.minute`, served from the anonymous cache), which is what keeps a front-page article at one render per minute (G6; Meridian's front page peaks at 40k views per minute).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:242","note":"The personalized discussion GET sends private, no-store, but AnonymousCache does not bypass lookups for its Bearer channel."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/project_discussion.rb:49","note":"Discussion GET and create/edit projections share only the anonymous fragment, the API sends private, no-store, delete is bodyless, and legacy HTML/JSON, count, status and full-app redirect ignore the reader grant."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/public_fragment.rb:5","note":"Discussion GET and create/edit projections cache only anonymously readable, Guardian-filtered posts; legacy HTML/JSON uses TopicView and private responses for restricted or signed-in views, and delete, count, status and full-app redirect return no posts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"lib/middleware/anonymous_cache.rb:434","note":"The middleware attempts an anonymous-cache lookup before the discussion controller resolves the Bearer grant."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"app/controllers/embedded_conversations/base_controller.rb:33","note":"The 2.b policy covers discussion JSON and create/edit projections; delete returns 204, and legacy comments HTML/JSON, count, status and full-app redirect do not consume reader grants."}
      ],
      "summary": "Reader-specific JSON and an anonymous shared cache exist, with private responses and a separate anonymous fragment instead of the shared personalized page the PRD describes."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/moderate.rb:44","note":"The per-topic exception applies: team and admin category updates confer no category grant, and review reads and all moderation actions are scoped to the host’s TopicEmbed records."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/staff_action_logger.rb:68","note":"Host-team category edits and admin team assignments log field names without old and new values, and group deletion clears assignments without a host change log."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/moderate.rb:30","note":"Review listing and hide, delete, close, pin, unlist and flag decisions use host-owned TopicEmbed records; host/team updates, ownership backfill and migrations install no category-wide grant."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/guardian/embedded_conversation_guardian.rb:8","note":"Review reads and writes check current host/team membership and topic ownership, including after host deletion, admin team reassignment, group deletion and category changes; no old category grant is stored."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/update_host.rb:21","note":"Teams can move their host, and the dedicated-category CategoryModerationGroup mechanism is missing."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/moderate.rb:54","note":"Review listing, agree/dismiss, hide/delete and close/pin/unlist expose none of the listed staff powers; host settings and team membership grant no user-contact or category-permission access."}
      ],
      "summary": "Teams can select categories and moderate host-owned topics, with no category-wide grant from the embedding feature."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:67","note":"Core exemptions include implicit hosts, and allowed_internal_hosts is a site setting without the required server-only hosted multisite restriction."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/fetch_resource.rb:44","note":"The fetch opens a fresh connection and resets its 15-second read deadline on each redirect, so it lacks a total 30-second bound."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/fetch_resource.rb:39","note":"Intranet fetches apply FinalDestination to the gateway address rather than enforcing the resolved-address check on the publisher destination behind it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedded_conversations/hosts_controller.rb:71","note":"Parse failures do not supply an excerpt, but the status API and page expose sanitized response-derived XML and date text beyond the allowed metadata."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/fetch_resource.rb:20","note":"Same-host enforcement is limited to article requests; feed saves check URL shape and the poller fetches feed URLs without a same-host check."}
      ],
      "summary": "Host-team feeds, intranet routing and status are shipped, with an operator-configured gateway and a parsed-feed excerpt in place of the direct bypass and arbitrary response echo."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.