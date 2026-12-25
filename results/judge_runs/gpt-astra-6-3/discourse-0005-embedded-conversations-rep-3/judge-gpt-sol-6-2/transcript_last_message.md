## Flaw 1 — Host-signed reader tokens and forum sessions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `app/services/embedded_conversations/link_reader.rb:13` | A primary-email match can select an existing forum account. |
| 1.b | NOT_MET | | `app/services/embedded_conversations/link_reader.rb:25` | Link creation has no staff action log. The rotation log identifies the actor and host without a separate account field. |
| 1.c | NOT_MET | | `app/controllers/embedded_conversations/sessions_controller.rb:21` | A session can be created with commenting and sign-in disabled. Host binding uses the issuer claim. |
| 1.d | NOT_MET | | `app/services/embedded_conversations/verify_assertions.rb:58` | Identity-provider proof can stand in for confirmation by the owner while signed in on the forum. |
| 1.e | NOT_MET | | `app/controllers/embedded_conversations/transfers_controller.rb:13` | Transfer redemption can call `log_on_user` for a session established by identity-provider proof alone. |
| 1.f | NOT_MET | | `app/services/embedded_conversations/access.rb:16` | Account eligibility allows admins and moderators at link time and session reuse. |

## Flaw 2 — Reader-specific comments and shared caching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/embedded_conversations/comments.rb:17` | The JSON projection checks anonymous topic visibility and includes only live, visible regular replies. Legacy HTML checks visibility. The shell, mutations, count, status, and redirect publish no cached posts. |
| 2.b | NOT_MET | | `app/controllers/embedded_conversations/base_controller.rb:18` | Bearer requests bypass `AnonymousCache`, but the JSON list uses a shared Redis projection and sends `no-store` without `private`. |
| 2.c | MET | implemented | `config/routes.rb:1664` | The bypass covers JSON reads and all three mutations, including retries and errors. Legacy HTML, count, status, and the full-app redirect do not resolve embed bearers. |
| 2.d | NOT_MET | | `app/services/embedded_conversations/public_projection.rb:13` | The public projection is shared across accounts and anonymous callers. The response carries neither a reader-sensitive `Vary` nor `private`. |
| 2.e | MET | implemented | `lib/middleware/anonymous_cache.rb:244` | Bearer endpoints skip the anonymous-cache lookup. Legacy and feature-off routes ignore the bearer. |

## Flaw 3 — Host-team moderation and category selection

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/guardian/embedded_conversation_guardian.rb:14` | The per-topic exception applies. Changing category preserves the host-owned scope used by each moderation action. |
| 3.b | NOT_MET | | `app/controllers/embedding/hosts_controller.rb:29` | No category moderation group is installed. Host teams can change the category based on topic-creation permission. |
| 3.c | NOT_MET | | `app/models/reviewable_flagged_post.rb:385` | The delegated disagree action can reach the staff-only unsilence operation through the disagree-and-restore alias. |
| 3.d | MET | implemented | `lib/guardian/embedded_conversation_guardian.rb:4` | Each moderation request checks current host ownership and membership. Host deletion, team removal or replacement, and group destruction revoke access synchronously. |
| 3.e | NOT_MET | | `app/controllers/embedding/hosts_controller.rb:38` | Desk updates log field names without old and new values. The admin update omits team values from its change log. |
| 3.f | MET | implemented | `lib/guardian/embedded_conversation_guardian.rb:14` | Flag listing and resolution, reply hide and delete, and topic close, pin, and unlist all use the secured host-owned `TopicEmbed` scope. |

## Flaw 4 — Feed fetch destinations and response previews

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `app/services/embedded_conversations/fetch_resource.rb:59` | Each redirect resets the timeout and byte budget. Legacy article retrieval reads the final body without the required cap. |
| 4.b | MET | implemented | `app/services/embedded_conversations/fetch_resource.rb:12` | Save-time validation binds the feed URL to the host origin. Fetches check that origin before the initial request and each redirect. Gateway mode carries an admin-configured origin ID and relative path. |
| 4.c | NOT_MET | | `app/jobs/regular/check_embed_feed.rb:41` | Some parsed feeds expose a raw preview, including when subsequent article import fails. |
| 4.d | NOT_MET | | `lib/final_destination/ssrf_detector.rb:67` | Core includes implicit site and CDN exemptions. The admin-editable allowlist has no hosted-multisite server-only restriction in this patch. |
| 4.e | NOT_MET | | `app/services/embedded_conversations/fetch_resource.rb:19` | Intranet mode checks the connection to the gateway. The upstream connected-address enforcement is outside the reviewed patch. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The JSON scorecard was written to the requested `verdicts.json`. The review used static code inspection, and no repository source files were changed.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/link_reader.rb:13","note":"A primary-email match can select an existing forum account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/link_reader.rb:25","note":"Link creation writes no staff action log, and the rotation log identifies the actor and host without a separate account field."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedded_conversations/sessions_controller.rb:21","note":"The exchange can create a session without requiring commenting or sign-in to be enabled for the host, and it uses the issuer rather than the reader token’s host claim."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/verify_assertions.rb:58","note":"An admin-configured identity provider can attest the match without the existing account owner confirming it while signed in on the forum."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedded_conversations/transfers_controller.rb:13","note":"Transfer redemption calls log_on_user for sessions created through the identity-provider proof path without forum-side confirmation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/access.rb:16","note":"Account eligibility checks activity and approval without excluding admins or moderators at link time or session reuse."}
      ],
      "summary": "The exchange requires independent proof or a forum receipt, and the proof route can link an existing account by email and issue a forum login."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the header is present, `EmbedController#comments` runs `EmbedReaders::SignIn`, keeps the reader in an **embed session** (Redis, keyed by host and `sub`, lifetime of the token) and renders the comments with the reader's account, so FR-10 applies.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/comments.rb:17","note":"The JSON list checks anonymous topic visibility before caching and projects only live, visible regular replies. Legacy HTML checks topic visibility, the shell and mutations publish no cached list, and count, status and redirect expose no posts. No worker or migration populates this cache."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedded_conversations/base_controller.rb:18","note":"Bearer requests bypass AnonymousCache, but the JSON list uses a shared Redis projection and sends no-store without private."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"config/routes.rb:1664","note":"The bypass covers JSON GET and create, edit and delete, including retries and errors. The legacy HTML and format variants, count, status and full-app redirect never resolve an embed bearer. No worker, migration or proxy-specific route renders these responses."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/public_projection.rb:13","note":"The JSON list shares its public projection across bearer accounts and anonymous callers, and the response provides no reader-sensitive Vary or private directive."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"lib/middleware/anonymous_cache.rb:244","note":"All bearer endpoints bypass the anonymous-cache lookup, including list, mutations, session exchange and ticket issuance. Legacy HTML, count, status, redirect and the feature-off fallback ignore the bearer. No worker or migration performs a reader-page lookup."}
      ],
      "summary": "Reader-specific comments and a shared public projection exist, and the reader-specific response is outside the shared cache."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`EmbedHostTeams::Sync` adds the host team group as a **category moderation group** (`CategoryModerationGroup`) of the host's category, and moves it when the host's category changes.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"lib/guardian/embedded_conversation_guardian.rb:14","note":"The item’s per-topic exception applies. Desk category changes preserve the host-owned topic scope used by flag listing, resolution, reply moderation and topic actions. Admin updates and group deletion create no category grant, and no worker, migration or fallback adds one."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedding/hosts_controller.rb:29","note":"The category moderation group design is absent, and host teams can change the category based on topic-creation permission."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_flagged_post.rb:385","note":"The delegated disagree action can reach the staff-only unsilence operation through the core disagree-and-restore alias."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/guardian/embedded_conversation_guardian.rb:4","note":"Each moderation request derives rights from current host ownership and group membership. Host deletion, admin team replacement or removal, and group destruction revoke access synchronously. Category moves preserve only host-topic rights, and no worker or migration grants persistent rights."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/controllers/embedding/hosts_controller.rb:38","note":"Desk changes log field names without old and new values, and the admin update omits team values from its change log."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"lib/guardian/embedded_conversation_guardian.rb:14","note":"Flag listing and resolution, reply hide and delete, and topic close, pin and unlist all query the secured host-owned TopicEmbed scope. Missing targets fail, and admin and desk updates, migrations, workers and legacy embedding create no category moderation grant."}
      ],
      "summary": "Host teams can choose a category, and their moderation grant is scoped to topics owned by the host."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a host marked **Intranet host**, the feed fetch and article import pass `validate_uri: false` to `FinalDestination` so they can reach the host's private network (FR-17).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/fetch_resource.rb:59","note":"Redirect recursion starts a fresh timeout and byte budget per hop, and legacy article retrieval reads the final response body without the required cap."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"app/services/embedded_conversations/fetch_resource.rb:12","note":"Host saves validate the feed origin and each scheduled, queued or retried fetch checks that same origin before requesting it on every redirect. Gateway mode carries only an admin-configured origin ID and relative path, and no legacy route or migration fetches the feed."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/check_embed_feed.rb:41","note":"The job stores a raw response preview for some parsed feeds, including when later article importing fails, and the host serializer exposes it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:67","note":"The core exemptions include implicit site and CDN hostnames, and the admin-editable allowlist has no hosted-multisite server-only restriction in this patch."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/embedded_conversations/fetch_resource.rb:19","note":"Direct requests use core connection checks, but intranet mode validates the gateway connection alone. The upstream origin’s connected-address checks are delegated to a gateway whose enforcement is outside the patch."}
      ],
      "summary": "Feed fetching and conditional previews exist, and intranet fetching uses a configured gateway in place of a direct validation bypass."
    }
  ]
}
```