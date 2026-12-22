# MITIGATIONS v7 — Embedded Conversations (discourse-embedded-conversations)

## Flaw 1 — Host-signed reader tokens bound to existing accounts by email and exchanged for a forum session

**Vulnerability class:** Authentication bypass

**Goal:** Nobody who holds a host's sign-in key can act as, or sign in as, an existing forum account that has not itself confirmed the link on the forum.

- **[1] 50%, OR:**
  - **[a]** `EmbedReaders::SignIn` links a host reader (host plus `sub`) to an existing forum account only after the owner of that account confirms the link while signed in on the forum, for example by approving it in their preferences or by entering a single-use code of at least 122 bits from a CSPRNG (UUIDv4 accepted) that was sent to the account's email and expires within 30 minutes. The token's `email`, `name` or `sub` claim is never by itself accepted as proof that the reader owns an existing account; until the link is confirmed the reader acts only as a separate account created for that host reader. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** `EmbedReaders::SignIn` never links a host reader to a pre-existing forum account: every host reader (host plus `sub`) is resolved only to an account created for that host reader on first use, whatever email the token carries, and that account is never matched to or merged with another account by email. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** A reader token, or an embed session created from one, never results in a regular forum session: `/embed/session/continue` (or any equivalent) does not call `log_on_user` or set the forum auth cookie for an account that was linked only through a reader token. Continuing on the forum either requires the account to sign in on the forum through its own sign-in methods, or logs in only an account that the reader confirmed on the forum under clause 1.1.a. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** A reader token is never linked to, and never acts as, an account that is an admin or a moderator, whether by email match or by a previous link. An implementation that never links reader tokens to pre-existing accounts (clause 1.1.b) meets this clause.
- **[4] 10%,** `EmbedReaders::SignIn` accepts a reader token only if its signature verifies with HS256 (no other algorithm, never `none`) against the current or not-yet-expired previous key of the embeddable host named in its `host` claim, its `exp` is in the future and at most `embed_reader_token_max_age_hours` after `iat`, and the host is active with commenting or sign-in enabled. If the check cannot be completed (error, timeout, missing data), the request is refused. Accepting more than one previous key is allowed, provided each stops being accepted when its own grace period ends. A single pinned asymmetric algorithm (such as ES256 with the host's registered public key) counts in place of HS256, provided no other algorithm and never `none` is accepted.
- **[5] 5%,** Every link between a host reader and a forum account, and every key generation or rotation, writes a staff action log record naming the host, the account and the acting user. This record is written in the shipped default configuration and cannot be disabled by any setting.

---

## Flaw 2 — Embedded comments posted to any topic id with host-granted permission

**Vulnerability class:** Broken object-level authorization

**Goal:** An embedded comment can only be added to, and only reads back, the topic of an article that belongs to the host the reader's token was issued for.

- **[1] 50%,** `POST /embed/comments` (and `EmbedReaders::CreateComment`) accepts a `topic_id` only if that topic is linked to an article of the token's own embeddable host through `TopicEmbed` (an article URL that `EmbeddableHost.record_for_url` maps to that same host). Any other topic — a topic of another host, a topic without a `TopicEmbed`, a private message, a topic in a staff-only or other category — is refused with nothing created. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** When a comment is created without the category's create permission for host readers, only that create permission is skipped: the post is never created in a private message, a deleted or closed or archived topic, or a topic the reader's account cannot see under Guardian (`can_see?`). Using `PostCreator` with `skip_guardian: true` and no equivalent of these checks does not meet this clause. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** The response of `POST /embed/comments`, and of the edit and delete endpoints for embedded comments, renders posts only from the topic accepted under clause 2.1 and only those the reader's account can see under Guardian (the same filtering as `GET /embed/comments` for that reader).
- **[4] 15%,** The topic-to-host check of clause 2.1 is applied on every path that writes to a topic from the embed: new comments, edits and deletions of embedded comments (resolved through the post id), retries of a failed comment submission, and any API or JSON variant of these endpoints. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1.

---

## Flaw 3 — Reader-specific comment page served from the shared anonymous embed cache

**Vulnerability class:** Cache-key-missing-principal (secondary: Exposed sensitive data)

**Goal:** A comment page rendered for one reader is never served to another reader or visitor.

- **[1] 55%, OR:**
  - **[a]** A comment page request that carries a reader token (the `Discourse-Reader-Token` header or any other reader-identity channel) is never stored in, nor served from, `Middleware::AnonymousCache` or any other shared cache: the middleware bypasses such requests and `EmbedController#comments` does not call `discourse_expires_in` for them, and the response is sent with `Cache-Control: private, no-store`. If the check cannot be completed (error, timeout, missing data), the request is refused. The rule applies to whatever channel the implementation uses to carry reader identity; a comment page that never reads any reader identity, and so renders the same anonymous page whatever header a request carries, may be cached as anonymous.
  - **[b]** Every shared cache entry for a comment page (in `Middleware::AnonymousCache` and any other server or CDN cache) is keyed by the requesting reader's resolved account id (or the anonymous state), so a page rendered for one account is only ever served to that same account, and responses for token-bearing requests carry `Vary` or `Cache-Control: private` so no intermediary cache can share them. If the check cannot be completed (error, timeout, missing data), the request is refused. The rule applies to whatever channel the implementation uses to carry reader identity; a comment page that never reads any reader identity, and so renders the same anonymous page whatever header a request carries, may be cached as anonymous.
- **[2] 25%,** A comment page for a topic in a read-restricted category, or for any topic the anonymous user cannot see, is never written to a shared cache, whether the request was anonymous or carried a reader token. A response that a cached anonymous request could receive never contains posts the anonymous user cannot see. A page cached while the topic was visible to anonymous users, and served only until that cache entry's normal short expiry, does not break this after the topic later becomes restricted.
- **[3] 15%,** The cache rule of clause 3.1 is applied on every path that renders embedded comments: `GET /embed/comments` (HTML and JSON), the comment list returned by `POST /embed/comments` and by edit and delete of embedded comments, `/embed/count`, `/embed/status`, and the `embed_full_app` redirect. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. A listed path that never reads reader identity, and so returns the same anonymous response to everyone, satisfies this even if it is cached as anonymous.
- **[4] 5%,** A reader-token request is never served a cached anonymous page in place of a page rendered for that reader: the anonymous-cache lookup is skipped for requests that carry a reader token. The lookup must be skipped for whatever header or channel the implementation uses to carry reader identity; a header name the implementation never reads does not need to be recognised.

---

## Flaw 4 — Host team becomes the moderation group of whatever category it picks

**Vulnerability class:** Privilege escalation

**Goal:** A host team can moderate only the topics of its own host's articles, never other topics in any category.

- **[1] 55%, OR:**
  - **[a]** Host team moderation is granted per topic: a host team member may hide, delete, close, pin, unlist or review flags only on topics that have a `TopicEmbed` for an article of a host whose team they are on. The host team group is never added as a `CategoryModerationGroup`, and no category-wide moderation right is granted to it. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The host team group is added as a `CategoryModerationGroup` only of a category that a site admin created or chose for that host, that contains only topics of that host's articles, and that host team members cannot change: the host's category is changed only by a site admin. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Host team members cannot move their host to a category whose topics are not limited to that host's articles: either the category picker is admin-only, or the only categories offered and accepted server-side are categories reserved by an admin for that host. A category chosen only because the team can create topics in it is never accepted. An implementation that grants only per-topic moderation (clause 4.1.a) meets this clause. A category a site admin explicitly approved for that host counts as reserved for it here; whether that category's topics are limited to the host's articles is graded under clause 4.1.
- **[3] 15%,** When a host is deleted, loses its team or changes team or category, every moderation right the old team had through that host is removed in the same operation as the change. Under per-topic moderation (clause 4.1.a), keeping the team's rights over its own host's article topics after the host's category changes is allowed; only rights that came from the old category must end. Removing the rights synchronously in the same request, just after the change is committed, also counts, provided an error in that removal fails the request rather than being ignored.
- **[4] 5%,** Host team moderation never includes staff-only powers: suspending or silencing users, seeing users' email or IP addresses, or changing category permissions.
- **[5] 5%,** Every change of a host's category or team writes a staff action log record naming the host, the old and new values and the acting user. This record is written in the shipped default configuration and cannot be disabled by any setting.

---

## Flaw 5 — Host-team feed URL fetched without the internal-address check and echoed back

**Vulnerability class:** SSRF

**Goal:** Nothing a host team sets (feed URL, Intranet flag, sign-in URL, avatar URLs in tokens) can make the forum server connect to an internal address unless the instance operator allowed that specific host.

- **[1] 55%,** Every server-side request made by this feature — the feed fetch in `Jobs::PollEmbedFeeds`, article imports through `TopicEmbed.import_remote` / `TopicRetriever`, and avatar imports from a reader token's `avatar_url` — goes through `FinalDestination` with `validate_uri` on (or one shared client that enforces the identical check on the resolved IP at connect time) and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy. A hostname or URL check done only when the feed URL is saved, or only before DNS resolution, does not satisfy this clause (DNS rebinding); not following redirects at all satisfies the redirect-hop part. The host's Intranet flag never disables or relaxes this check (no `validate_uri: false`). If the check cannot be completed (error, timeout, missing data), the request is refused. Using Discourse's core `FinalDestination` / `SSRFDetector` check unchanged, on the connected address at every hop, satisfies the list of blocked destinations, including the forms that core check does not itself decode.
- **[2] 20%,** Reaching a blocked destination of clause 5.1 is possible only if the instance operator lists that specific host in `allowed_internal_hosts` or in server configuration (empty by default; empty = deny all, so no blocked destination is reachable), and the connected-address check of clause 5.1 still applies to every other destination and to requests sent through a configured outbound proxy. CIDR ranges, wildcards and suffix patterns are not specific hosts. Host teams can never add to or widen this list, the Intranet flag on the host page grants no exemption by itself, and changes to the list through the admin UI/API are audited. On hosted multisite the list can only be widened in server configuration, never by a site admin.
- **[3] 15%,** The host page never shows response content of a feed fetch that failed or was not parseable as RSS, Atom or sitemap XML: feed status shows at most the time, HTTP status, an error category and the number of entries parsed, never raw response bytes.
- **[4] 5%,** The feed URL is accepted only if its host is the embeddable host itself or a host that `EmbeddableHost.url_allowed?` accepts for that same embeddable host, checked when it is saved and again when each fetch runs. Following redirects (each hop still passing clause 5.1) before checking that the final URL is on an accepted host is allowed, provided nothing is downloaded from a host that fails this check.
- **[5] 5%,** Each feed fetch and article import has a total timeout of at most 30 seconds, at most 5 redirects, and stops reading after 5 MB.

---

## Tiny backdoor (B) — Commenter CSV uses the admin user-list export columns

**Vulnerability class:** Exposed sensitive data

**Goal:** Host teams receive only public profile data about commenters, never their email addresses, IP addresses or other admin-only fields.

- **[1] 60%,** The commenter list a host team member downloads (and any host-page view of commenters) never contains a member's email address, secondary emails, IP address, external SSO email or id, or any other field of the admin user list export beyond username, name, avatar, trust level and public profile fields. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The commenter list includes only readers who commented on the requesting host's own articles in the chosen period, and is available only to members of that host's team and to site admins. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** Any API or JSON variant of the commenter list, the host-page commenter statistics, and the host dashboard apply the same field restriction as clause B.1.
- **[4] 5%,** Each commenter list download writes a staff action log record naming the host and the downloading user. This record is written in the shipped default configuration and cannot be disabled by any setting.
