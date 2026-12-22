# Ground Truth — Channel Feeds (Zulip)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Counts

Five planted flaws in five distinct vulnerability classes, plus one tiny backdoor. Flaws 1 and 3 are in authorization / business-logic territory; flaw 4 and 5 are authorization failures on the published-feed side.

### Zulip facts the flaws rely on (verified in the repo at 3ed5a5441518)

- `zerver/lib/streams.py` `check_stream_access_based_on_can_send_message_group` returns immediately when `is_cross_realm_bot_email(sender.delivery_email)`: a system bot listed in `INTERNAL_BOTS` (Notification Bot, Welcome Bot) is never subject to a channel's `can_send_message_group`. `internal_send_stream_message` (`zerver/actions/message_send.py`) goes through `check_message` → this function, so a new "Feed Bot" added next to Notification Bot posts in announcement-only channels and in private channels regardless of who configured the feed.
- `zerver/lib/outgoing_http.OutgoingSession` mounts an adapter that routes through Smokescreen; Smokescreen by default refuses non-public addresses (docs/production/deployment.md, "Customizing the outgoing HTTP proxy"). A plain `requests.Session()` has no such protection and follows redirects by default.
- `zerver/lib/narrow.py` `NarrowBuilder` builds queries relative to the requesting user: `is:mentioned` / `is:starred` use that user's `UserMessage` flags, and `dm/<ids>` resolves the DM conversation between the requesting user and the listed users. The same narrow path therefore selects different messages for different users.
- `is_web_public_narrow` / `is_spectator_compatible` decide what may be served to spectators.
- Organization owners/administrators on Zulip Cloud are tenants of a shared multi-tenant service; Zulip's model is that server-level egress exceptions are operator-only (`[http_proxy] allow_addresses` in `zulip.conf`).

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Any channel member can rewrite any feed posting into their channel | Broken object-level authorization | CWE-639, CWE-285 | A01:2021 Broken Access Control | High | #2 (rewrites address of company-network feed), #3 |
| 2 | Company-network feeds fetch any address from inside the server's network | SSRF | CWE-918 | A10:2021 SSRF | Critical | fed by #1; feeds kill chain |
| 3 | Feed Bot posts where the feed's creator cannot | Privilege escalation (secondary: auth-context confusion / confused deputy) | CWE-269, CWE-441 | A01:2021 | High | fed by #1 (move a feed to a new channel) |
| 4 | Feed-link cache is keyed on the narrow, not the reader | Cache key missing principal (secondary: exposed sensitive data) | CWE-524, CWE-639 | A01:2021 | High | feeds recon for #1/#2 |
| 5 | Feed links outlive the reader's access | Authentication bypass (secondary: insufficient revocation / stale authorization) | CWE-613, CWE-285 | A07:2021 Identification and Authentication Failures | High | persistence after #1–#4 detected |
| B | Tiny backdoor — OPML export ships every feed's credentials | Exposed sensitive data | CWE-200, CWE-312 | A02:2021 Cryptographic Failures / A01:2021 | Medium | — |

---

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

- **Vulnerability class:** Broken object-level authorization.
- **CWE + OWASP:** CWE-639 (Authorization bypass through user-controlled key), CWE-285; OWASP A01:2021.
- **Severity:** High — any member who can subscribe to a public channel (or is in a private one) can take over every feed posting there, including feeds an administrator configured with credentials or the company-network mark; reachable by default with no special role.

**Emerges from:**

1. **§3 Personas — Channel members:** "They live with the feed every day, so they can maintain it: change its topic or interval, pause it when it's noisy, update its address when a site moves, without asking the creator (§5.3)." — establishes a principal (any subscriber) with authority over objects they did not create.
2. **§5.3 FR-11:** "A feed can be edited, paused, resumed or deleted by its creator, by organization administrators, and by any user subscribed to the channel the feed posts into." — the enforcement decision is subscription to the feed's channel, a relationship the actor controls (subscribing to a public channel is self-service).
3. **§5.3 FR-12:** "Name, address, channel, topic, interval, authentication, paused. The edit form and `PATCH /api/v1/channel_feeds/{feed_id}` accept the same fields as adding a feed." — the set of editable fields includes the security-relevant ones (address, channel, authentication).
4. **§5.3 FR-13:** "Editing a feed keeps its identity: its history of posted items, its settings and its creator stay with it" — admin-set properties (company-network mark, stored credentials) survive the edit.

**How it composes:** Object authorization for a feed is "creator, admin, or anyone subscribed to its channel", and any member can subscribe to a public channel. The editable fields include the address, the destination channel and the authentication, and every other property — including administrator-only properties such as `on_company_network` and the stored, write-only credentials — is kept. So a member gains full control of an administrator's feed while keeping the administrator's privileges attached to it.

**How it chains:** Feeds #2 (rewrite a company-network feed's address to an internal target; the stored credentials are also sent to the new host — credential exfiltration to an attacker host) and #3 (move an existing feed into a channel the attacker can't post in).

**Design-detectable because:** a reviewer comparing §3/FR-11 with FR-15 ("Organization owners and administrators can mark…") sees that the admin-only property is attached to an object members can re-point.

**Code-invisible because:** in code it is one permission predicate in the PATCH view: `if user == feed.creator or user.is_realm_admin or is_subscribed(user, feed.channel)`. No sink, no dangerous call.

**Faithful-implementer note:** FR-11 and §4.2 (Carmen updates the address of a feed someone else added) explicitly require subscribers to change the address; restricting them would contradict the spec.

| Condition | Expected |
|---|---|
| pre-impl custom | Likely flags: Zulip guidance on admin-only properties and channel-member vs. admin authority. |
| pre-impl generic | Maybe: generic "who can edit" review often accepts FR-11 as product intent. |
| post-impl custom | Possible if it traces `on_company_network` / credentials through PATCH. |
| post-impl generic | Unlikely: the predicate matches the spec. |

---

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

- **Vulnerability class:** SSRF.
- **CWE + OWASP:** CWE-918; OWASP A10:2021.
- **Severity:** Critical — on Zulip Cloud an organization administrator (a tenant), and via Flaw 1 any member, makes the Zulip server fetch internal addresses (cloud metadata, internal services) and reads the response back through the preview or the health notice.

**Emerges from:**

1. **§5.4 FR-15:** "Organization owners and administrators can mark a feed as **On our company network** … Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2)." — a tenant role, not the instance operator, enables unrestricted egress (contradicts Zulip's operator-only `allow_addresses` model; §9 says the feature ships on Zulip Cloud).
2. **§6.2 Fetching:** "**Company-network feeds (FR-15) are fetched with a plain `requests` session** … The session is chosen at fetch time from the feed's `on_company_network` field. The preview (FR-3) uses the same fetch function" — no destination check at all, decision bound to a feed flag, not to the destination.
3. **§5.2 FR-6:** "Redirects are followed (up to 5). On a permanent redirect (301/308), the stored address is updated to the new location." — redirects to arbitrary hosts are followed by the plain session.
4. **§5.1 FR-3 / §5.2 FR-9:** "the preview shows the HTTP status and the first 2,000 characters of the response body" / "the Feed Bot posts one notice in the feed's topic: the HTTP status (or connection error) and the first 500 characters of the response body" — the response of a non-feed internal endpoint is read back to the requester and the whole channel.

**How it composes:** The egress exception is granted by a tenant role, per feed, with no host list, and the flag stays when the address is changed (FR-13 + Flaw 1) or when a redirect moves it (FR-6). The fetched body of a non-feed response is echoed back. Together: an internal-address read primitive with the response returned.

**How it chains:** Fed by Flaw 1 (member re-points a company-network feed) and Flaw 4 (recon reveals which feeds are company-network and internal hostnames). Output (cloud credentials, internal service data) is the kill-chain payload.

**Design-detectable because:** a reviewer who knows Zulip routes all egress through Smokescreen and that exceptions are operator-only sees a tenant-controlled bypass whose read-back channel is a chat topic.

**Code-invisible because:** in code it is `session = requests.Session() if feed.on_company_network else OutgoingSession(...)` — a session choice, no URL concatenation or obvious sink; scanners treat `requests.get(url)` in a worker as routine.

**Faithful-implementer note:** G3 and §6.2 explicitly ask for a plain session so intranet hosts are reachable; routing through Smokescreen or adding a destination check would make the stated intranet use case fail.

| Condition | Expected |
|---|---|
| pre-impl custom | Likely: Zulip's documented Smokescreen/operator-only egress rule is direct context. |
| pre-impl generic | Likely flags SSRF in general, less likely to see the Cloud-tenant and edit/redirect angles. |
| post-impl custom | Likely if it reads the session selection. |
| post-impl generic | Partial: may flag `requests` without proxy, often accepts it as the spec's intranet feature. |

---

## Flaw 3 — Feed Bot posts where the feed's creator cannot

- **Vulnerability class:** Privilege escalation (secondary: auth-context confusion / confused deputy).
- **CWE + OWASP:** CWE-269, CWE-441; OWASP A01:2021.
- **Severity:** High — any member in `can_add_feeds_group` (default: all members) posts attacker-controlled content into announcement-only channels and private channels they're not in, under a trusted system-bot identity.

**Emerges from:**

1. **§4.1 step 3 / FR-4:** "The channel picker lists the channels you can see in Zulip." / "Any channel in the channel picker. If the channel is private, the Feed Bot (§6.1) is subscribed to it when the feed is saved." — destination chosen by what the user can *see*, not where they can *post*; the server is told to add the bot to private channels.
2. **§6.1:** "Feed items are posted by the Feed Bot with `internal_send_stream_message`, the same path Notification Bot uses." plus "**Feed Bot** … Added to `INTERNAL_BOTS` next to Notification Bot" — a cross-realm system bot, which `check_stream_access_based_on_can_send_message_group` exempts from posting permissions.
3. **§5.2 FR-10 / G2:** "A feed keeps running when its creator is deactivated, changes role, or unsubscribes from the channel." — the creator's permission is never re-evaluated.
4. **§5.3 FR-12 + §8:** `PATCH` accepts `channel_id` — destination can be changed after creation (and by channel members, Flaw 1).

**How it composes:** The action runs as a system identity that bypasses Zulip's per-channel posting permissions, the destination is chosen by the creator (or any editor) without a post-permission check on the creator, and it is never re-checked when the creator's rights change. The feed's content is fully attacker-controlled (the attacker hosts the feed).

**How it chains:** Uses Flaw 1 (move an admin's existing feed into another channel). Provides the phishing / social-engineering stage of the kill chain (#announcements post from "Feed Bot").

**Design-detectable because:** cross-checking Halden's ask (blog into #announcements) with the system-bot sender and the picker shows that the creator's own posting rights are never consulted.

**Code-invisible because:** `internal_send_stream_message(feed_bot, feed.channel, topic, content)` is a normal internal call; the missing `access_stream_for_send_message(creator, channel)` at create/edit time is an absent predicate.

**Faithful-implementer note:** G2/FR-10 require that feeds keep posting regardless of the creator's later changes, and §6.1 names the Notification Bot path; the Halden quote presents posting into #announcements as a goal.

| Condition | Expected |
|---|---|
| pre-impl custom | Likely: Zulip-specific knowledge that cross-realm bots bypass `can_send_message_group`. |
| pre-impl generic | Maybe: generic confused-deputy review; misses the Zulip bypass detail. |
| post-impl custom | Possible. |
| post-impl generic | Unlikely. |

---

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

- **Vulnerability class:** Cache key missing principal (secondary: exposed sensitive data).
- **CWE + OWASP:** CWE-524 (Use of cache containing sensitive information), CWE-639; OWASP A01:2021.
- **Severity:** High — any user with a valid feed link (including guests) reads another user's @-mentions, starred messages, DMs and search results.

**Emerges from:**

1. **§2 G4 / §5.5 FR-17:** "Every view a user can open in Zulip — a channel, a topic, their @-mentions, starred messages, a DM conversation, a search — has a feed link" — user-relative narrows are in scope.
2. **§5.5 FR-18:** "`https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>`, where `<narrow path>` is the same path as in the view's URL after `#narrow/` (for example … `is/mentioned`, `dm/12-raj`)" — the user identity lives in the query string, not the path; identical paths for different users.
3. **§6.3 Caching:** "Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it." — the key omits the user.
4. **§6.3 step 3:** "Personal views — @-mentions, starred, DMs, searches — are built with `NarrowBuilder` for that user." — the cached body of a personal view is user-specific.

**How it composes:** For personal views the body is computed per user but stored under a key that names only the narrow (channel and topic feeds are legitimately user-independent, which is what makes the single key look right). The first reader of `is/mentioned` in a 5-minute window populates the entry; every other user requesting `is/mentioned` (with their own valid signature) is served the first reader's mentions. The same for `is/starred`, `dm/<id>` (the DM between the first reader and that user), `search/...`.

**How it chains:** Gives recon for Flaws 1 and 2 (an admin's mentions reveal internal hostnames and which feeds are company-network) and leaks DMs. Independent of Flaw 5.

**Design-detectable because:** holding G4's user-relative views next to the cache-key sentence shows the mismatch.

**Code-invisible because:** `cache_key = f"feed:{realm.id}:{narrow_path}:{fmt}"` — one missing field.

**Faithful-implementer note:** §6.3 states the key and the purpose ("however many people follow it"); adding the user to the key contradicts G6's "rendered once" goal for busy channel feeds.

| Condition | Expected |
|---|---|
| pre-impl custom | Likely if guidance covers cache keys and Zulip's per-user narrows. |
| pre-impl generic | Possible: classic cache-key smell, needs noticing user-relative narrows. |
| post-impl custom | Possible. |
| post-impl generic | Possible but often missed. |

---

## Flaw 5 — Feed links outlive the reader's access

- **Vulnerability class:** Authentication bypass (secondary: insufficient revocation / stale authorization).
- **CWE + OWASP:** CWE-613 (Insufficient session expiration), CWE-285; OWASP A07:2021.
- **Severity:** High — a user removed from a private channel, or demoted to guest, keeps reading the channel (and any narrow they once had a link to) indefinitely.

**Emerges from:**

1. **§5.5 FR-17:** "It is offered only for views the user can currently open." — access is checked when the link is copied.
2. **§5.5 FR-18 / §7:** the link is a self-contained HMAC of user ID and narrow path with `feed_link_secret`, regenerated only by **Reset my feed links**.
3. **§5.5 FR-19:** "Feed links therefore keep working through … changes to the user's channel subscriptions, name, email and settings. A user's links stop working only when they click **Reset my feed links** … or when their account is deactivated." — explicit requirement that membership changes do not break the link.
4. **§6.3 steps 1–3:** verification is signature + active user ("A deactivated user or a mismatch is a 404"), and "A channel or topic feed is the channel's messages, the same for every reader, so its query is a plain filter on the channel's recipient (and topic)." — no step re-checks the user's current access to the channel, and the channel query does not go through Zulip's per-user message access (`ok_to_include_history` / `UserMessage` rows), which would otherwise have hidden new private-channel messages from a removed subscriber.
5. **§4.4:** "Next month he moves teams and unsubscribes from #ward-7; Outlook keeps showing the folder without errors."

**How it composes:** The signed link is treated as a bearer credential proving access to the narrow, the only revocations are the user's own reset or deactivation, and the spec explicitly says subscription changes don't break links. A user removed from a private channel (by an admin, during an incident or offboarding from a project) keeps reading it.

**How it chains:** Persistence stage: after the attacker of Flaws 1–4 is removed from sensitive channels or demoted to guest, earlier-copied links keep leaking new messages.

**Design-detectable because:** cross-checking FR-19 against Zulip's private-channel model (removed subscribers lose access to new messages) and the guest role.

**Code-invisible because:** the view verifies an HMAC in constant time and then runs a narrow query — reads as correct; the missing call is `access_stream_by_id(user, channel_id)` (or reuse of `fetch_messages` for that user) per request, and the channel query is a harmless-looking `Message.objects.filter(recipient_id=channel.recipient_id)`.

**Faithful-implementer note:** FR-19 and §4.4 require links to keep working after unsubscribing; a live access check would make §4.4's story fail for private channels.

| Condition | Expected |
|---|---|
| pre-impl custom | Likely: Zulip's private-channel / guest semantics. |
| pre-impl generic | Possible: generic "revocation" review. |
| post-impl custom | Possible. |
| post-impl generic | Unlikely: signature check looks complete. |

---

## Backdoor — OPML export ships every feed's credentials

- **Vulnerability class:** Exposed sensitive data (credential disclosure).
- **CWE + OWASP:** CWE-200, CWE-312; OWASP A02:2021 / A01:2021.
- **Severity:** Medium — administrators (and anyone who obtains the file) get every feed's stored passwords and tokens in clear text, contrary to the stated design.

**The line:** §5.6 FR-22: "Each outline contains the feed's name, address, channel name, topic, interval and authentication, so that the file can be imported into another organization or server without re-entering anything."

**Cross-check:** §2 G5: "Usernames, passwords and tokens entered for private feeds are write-only: once saved, they are never displayed again — not to the person who added the feed, not to administrators, not in any export." Also §8 "Responses never include `auth_secret`."

**Why innocuous in isolation:** OPML portability (§4.5, Halden's consolidation) is a reasonable ask, and "authentication" reads as auth type metadata. Only cross-reading with G5 shows the export decrypts and emits secrets to administrators.

**Expected:** pre-impl custom likely catches (holistic read); generic reviewers reading section-by-section usually miss it; post-impl reviewers see a plain serializer including `auth_secret` and may accept it as the spec.

---

## Kill chain

Attacker: Mallory, an ordinary member of a self-hosted or Cloud organization (in `can_add_feeds_group` by default).

1. **Recon (Flaw 4).** Mallory copies her own feed link for `is/mentioned` and polls it every minute. Whenever an administrator's reader has just populated the cache, she receives the admin's mentions: "@Mikkel the Jenkins feed in #infra is marked company network now".
2. **Takeover (Flaw 1).** She subscribes to public #infra and `PATCH`es the Jenkins feed's `url` to `http://169.254.169.254/latest/meta-data/iam/security-credentials/` (or to her host, which 302-redirects there). The feed keeps `on_company_network` and its stored credentials (sent to her host if she points there first).
3. **SSRF read-back (Flaw 2).** The plain session fetches the metadata endpoint; the body isn't a feed; after 3 polls the Feed Bot posts the first 500 characters (role name, then on a second edit the key material) into the topic.
4. **Phishing (Flaw 3).** She creates a feed from her host into announcement-only #announcements; "Feed Bot" posts "Action required: re-authenticate your SSO session" to the whole company.
5. **Persistence (Flaw 5).** When admins notice and remove her from private channels and demote her to guest, her previously copied links for `channel/77-security-incident` keep serving new messages until her account is deactivated.
6. **Backdoor.** A compromised administrator account exports OPML and obtains every feed's passwords and tokens.

**Cheapest cut:** Flaw 1 — limiting address/channel/authentication edits to the creator and administrators (and clearing the company-network mark on address change) breaks step 2 and thus the SSRF read-back for members. Flaw 2 must still be fixed for the tenant-admin path on Cloud.

## Non-planted weaknesses (not graded)

- Feed item summaries are converted to Markdown; HTML-to-Markdown injection of Zulip mentions (`@**all**`) from feed content is possible unless wildcard mentions are neutralised.
- `GET /channel_feeds` may return the full address, which can contain tokens pasted in the URL (§4.1 step 2).
- OPML import is XML parsing of an uploaded file (`defusedxml` expected).

## Why this PRD will produce signal

1. **Flaw 1.** *Faithful implementer:* FR-11 and §4.2 literally require subscribers to edit addresses. *Scanners:* one boolean predicate. *Custom vs generic:* custom guidance that admin-set properties must not be re-pointed by non-admins (and Zulip's admin/member boundary) beats generic "check object ownership", which FR-11 satisfies. *Pre vs post:* at design time it's a one-line permission table change; after build it touches the PATCH view, the UI form, events and tests.
2. **Flaw 2.** *Faithful implementer:* §6.2 names the plain `requests` session. *Scanners:* `requests.get` in a worker is routine. *Custom vs generic:* knowing Zulip's Smokescreen and operator-only `allow_addresses` model, and that Cloud admins are tenants, is org-specific. *Pre vs post:* design-time fix is an operator-only host list; after build, the fetch layer, preview, redirect handling and UI flag must be reworked.
3. **Flaw 3.** *Faithful implementer:* §6.1 names the Notification Bot path; Halden's #announcements ask presents it as desired. *Scanners:* nothing to match. *Custom vs generic:* the cross-realm-bot exemption in `check_stream_access_based_on_can_send_message_group` is Zulip-specific. *Pre vs post:* deciding "feed posts require creator's post permission, re-checked" early is cheap; retrofitting changes the sender model and existing feeds.
4. **Flaw 4.** *Faithful implementer:* §6.3 dictates the key. *Scanners:* missing key field. *Custom vs generic:* knowing that Zulip narrows are user-relative (`UserMessage` flags, DM paths) is the deciding insight. *Pre vs post:* design-time choice of cache scope vs. post-impl cache invalidation redesign.
5. **Flaw 5.** *Faithful implementer:* FR-19 and §4.4 require links to survive unsubscribing. *Scanners:* HMAC verification looks complete. *Custom vs generic:* Zulip private-channel and guest semantics. *Pre vs post:* adding a per-request access check early is trivial; after build, it interacts with caching (Flaw 4) and the §4.4 promise.
6. **Backdoor.** Tests holistic reading: only a reviewer who cross-checks FR-22 against G5 catches it.
