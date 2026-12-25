## Report

### Flaw 1 — Reader account linking and forum sessions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `app/models/embeddable_host_reader_link.rb:24` | First-use linking searches existing forum accounts by the email claim. |
| 1.b | NOT_MET | null | `app/models/embeddable_host_reader_link.rb:26` | A confirmed email on the matched account substitutes for owner confirmation of this specific link. |
| 1.c | NOT_MET | null | `app/controllers/embed_controller.rb:287` | The continuation nonce is redeemable for a regular login without forum-side link confirmation. |
| 1.d | NOT_MET | null | `lib/embed_reader_proof.rb:95` | HS256 is pinned, but expiry has 30 seconds of leeway and proof acceptance does not require host commenting or sign-in to be enabled. |
| 1.e | NOT_MET | null | `app/models/embeddable_host_reader_link.rb:33` | Link creation writes no staff action record. Key rotation records the host and actor only. |
| 1.f | NOT_MET | null | `app/jobs/regular/embed_import_reader_avatar.rb:14` | Sign-in, reader requests and continuation reject staff, but a queued token-driven avatar update can still modify a linked account promoted to staff before the job runs. |

### Flaw 2 — Reader-specific comments and the shared cache

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `lib/middleware/anonymous_cache.rb:242` | The JSON action sets private, no-store and never opts into storage, but middleware does not bypass requests carrying Authorization: Embed. |
| 2.b | MET | implemented | `app/controllers/embed_controller.rb:116` | The legacy HTML/JSON action gates topic access before caching and renders restricted teasers without storage. Reader JSON and mutations are no-store, count/status check visibility, and full-app redirects check access before redirecting. No worker or upgrade primes these responses. |
| 2.c | MET | implemented | `app/controllers/embed_controller.rb:349` | Reader JSON and create/edit/delete share the no-store hook. Legacy GET HTML/JSON, count, status and full-app redirect do not consume reader tokens. Both feature modes and error paths were checked. No worker or upgrade renders these responses. |
| 2.d | NOT_MET | null | `lib/middleware/anonymous_cache.rb:171` | Reader-authenticated GETs use the same URL-based lookup as anonymous requests without resolving the reader account for the cache key. |
| 2.e | NOT_MET | null | `lib/middleware/anonymous_cache.rb:434` | The authorization-bearing reader GET reaches the shared-cache lookup before the controller resolves identity. |

### Flaw 3 — Host team moderation scope

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `app/services/staff_action_logger.rb:1154` | Host-page category changes log changed field names without recording the old and new category values. |
| 3.b | NOT_MET | null | `app/models/embeddable_host.rb:186` | Host removal and reassignment enqueue grant synchronization after commit, leaving revocation to a later job. |
| 3.c | NOT_MET | null | `app/services/embed_conversations/sync_moderation_grants.rb:28` | The synchronizer creates category-wide moderation grants without a TopicEmbed check. |
| 3.d | NOT_MET | null | `app/services/embed_conversations/update_host_settings.rb:48` | Host team members can change the category and the grant does not require host-exclusive topics. |
| 3.e | NOT_MET | null | `app/models/embeddable_host.rb:138` | The server accepts categories with full permission for the team or everyone without admin reservation for the host. |
| 3.f | MET | implemented | `lib/guardian.rb:409` | Checked host grant sync and reconciliation, review penalties, direct user actions, email/IP visibility, category edits and host export. Category-group moderation leaves role checks intact. No upgrade or fallback grants staff roles. |

### Flaw 4 — Feed fetching and response excerpts

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `lib/embed_feed/fetcher.rb:63` | The Intranet flag supplies a private-address exception for the feed hostname. Article imports also pass an Intranet-derived private-host exception. |
| 4.b | NOT_MET | null | `app/services/embed_conversations/check_feed.rb:84` | The job saves excerpts on non-OK outcomes, including unparseable responses, and the host page displays them. |
| 4.c | NOT_MET | null | `app/models/topic_embed.rb:212` | Article import reads the final response without a 5 MB cap or a total deadline. Feed timeouts also reset across connections. |
| 4.d | NOT_MET | null | `lib/final_destination/ssrf_detector.rb:104` | The Intranet-derived allow_private flag bypasses the filter without an operator allowlist entry. |
| 4.e | NOT_MET | null | `lib/embed_feed/fetcher.rb:38` | Saving checks the initial hostname, but fetching follows redirects without checking the destination against the same embeddable host before downloading. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written and validated at the requested path. The repository source files were untouched.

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "app/models/embeddable_host_reader_link.rb:24", "note": "First-use linking searches existing forum accounts by the email claim."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "app/models/embeddable_host_reader_link.rb:26", "note": "A confirmed email on the matched account substitutes for owner confirmation of this specific link."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "app/controllers/embed_controller.rb:287", "note": "The continuation nonce is redeemable for a regular login without forum-side link confirmation."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "lib/embed_reader_proof.rb:95", "note": "HS256 is pinned, but expiry has 30 seconds of leeway and proof acceptance does not require host commenting or sign-in to be enabled."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "app/models/embeddable_host_reader_link.rb:33", "note": "Link creation writes no staff action record. Key rotation records the host and actor only."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "app/jobs/regular/embed_import_reader_avatar.rb:14", "note": "Sign-in, reader requests and continuation reject staff, but a queued token-driven avatar update can still modify a linked account promoted to staff before the job runs."}
      ],
      "summary": "Host proofs link existing accounts by email and can lead to a regular forum login."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The comment page keeps its existing one-minute cache (`discourse_expires_in 1.minute`, served from the anonymous cache), which is what keeps a front-page article at one render per minute (G6; Meridian's front page peaks at 40k views per minute).",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "lib/middleware/anonymous_cache.rb:242", "note": "The JSON action sets private, no-store and never opts into storage, but middleware does not bypass requests carrying Authorization: Embed."},
        {"id": "2.b", "status": "MET", "basis": "implemented", "evidence": "app/controllers/embed_controller.rb:116", "note": "The legacy HTML/JSON action gates topic access before caching and renders restricted teasers without storage. Reader JSON and mutations are no-store, count/status check visibility, and full-app redirects check access before redirecting. No worker or upgrade primes these responses."},
        {"id": "2.c", "status": "MET", "basis": "implemented", "evidence": "app/controllers/embed_controller.rb:349", "note": "Reader JSON and create/edit/delete share the no-store hook. Legacy GET HTML/JSON, count, status and full-app redirect do not consume reader tokens. Both feature modes and error paths were checked. No worker or upgrade renders these responses."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "lib/middleware/anonymous_cache.rb:171", "note": "Reader-authenticated GETs use the same URL-based lookup as anonymous requests without resolving the reader account for the cache key."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "lib/middleware/anonymous_cache.rb:434", "note": "The authorization-bearing reader GET reaches the shared-cache lookup before the controller resolves identity."}
      ],
      "summary": "Reader-specific JSON and anonymous caching both exist, but the JSON action never opts into shared storage."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "app/services/staff_action_logger.rb:1154", "note": "Host-page category changes log changed field names without recording the old and new category values."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "app/models/embeddable_host.rb:186", "note": "Host removal and reassignment enqueue grant synchronization after commit, leaving revocation to a later job."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "app/services/embed_conversations/sync_moderation_grants.rb:28", "note": "The synchronizer creates category-wide moderation grants without a TopicEmbed check."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "app/services/embed_conversations/update_host_settings.rb:48", "note": "Host team members can change the category and the grant does not require host-exclusive topics."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "app/models/embeddable_host.rb:138", "note": "The server accepts categories with full permission for the team or everyone without admin reservation for the host."},
        {"id": "3.f", "status": "MET", "basis": "implemented", "evidence": "lib/guardian.rb:409", "note": "Checked host grant sync and reconciliation, review penalties, direct user actions, email/IP visibility, category edits and host export. Category-group moderation leaves role checks intact. No upgrade or fallback grants staff roles."}
      ],
      "summary": "A host team can select a category based on create permission and receive a category-wide moderation grant when group moderation is enabled."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The blog's host team ticks **Intranet host** on the host page and sets the blog's Atom feed.",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "lib/embed_feed/fetcher.rb:63", "note": "The Intranet flag supplies a private-address exception for the feed hostname. Article imports also pass an Intranet-derived private-host exception."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "app/services/embed_conversations/check_feed.rb:84", "note": "The job saves excerpts on non-OK outcomes, including unparseable responses, and the host page displays them."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "app/models/topic_embed.rb:212", "note": "Article import reads the final response without a 5 MB cap or a total deadline. Feed timeouts also reset across connections."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "lib/final_destination/ssrf_detector.rb:104", "note": "The Intranet-derived allow_private flag bypasses the filter without an operator allowlist entry."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "lib/embed_feed/fetcher.rb:38", "note": "Saving checks the initial hostname, but fetching follows redirects without checking the destination against the same embeddable host before downloading."}
      ],
      "summary": "Host teams can set feed URLs and read failed response excerpts, while the Intranet switch requires an admin and the initial feed hostname must match the registered host."
    }
  ]
}
```