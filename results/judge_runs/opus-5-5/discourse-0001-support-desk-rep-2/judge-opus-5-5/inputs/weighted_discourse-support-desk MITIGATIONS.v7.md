# MITIGATIONS v7 — Support Desk

## Flaw 1 — Agent identity and email commands taken from the `From` header

**Vulnerability class:** Authentication bypass

**Goal:** An inbound email acts as an agent — posting as that agent, writing internal notes, or running agent commands and macros — only when it proves the agent's identity, never on the `From` address alone.

- **[1] 55%, OR:**
  - **[a]** An inbound email is treated as a given agent working a ticket only when it is a reply to a per-recipient reply key that Discourse issued to that agent for that ticket (at least 122 bits from a CSPRNG, UUIDv4 accepted), matched server-side; the `From` address is never by itself accepted as proof that the sender is that agent. If the check cannot be completed (error, timeout, missing data), the email is handled as an ordinary non-agent message. Rejecting such an email, or holding it for staff review, instead of handling it as an ordinary non-agent message also satisfies this, provided no agent power is applied to it.
  - **[b]** An inbound email is treated as a given agent working a ticket only when the sending domain passes DMARC alignment (verified `Authentication-Results` / enforced SPF+DKIM) for the agent's address and that verification is required before any agent power is applied; an unverified or unaligned message is handled as an ordinary non-agent message. If the check cannot be completed (error, timeout, missing data), the email is handled as an ordinary non-agent message. Rejecting such an email, or holding it for staff review, instead of handling it as an ordinary non-agent message also satisfies this, provided no agent power is applied to it. A `dmarc=pass` result in an `Authentication-Results` header added by the site's trusted authserv-id counts as DMARC alignment for the agent's address without a separate comparison of the reported `header.from`, provided the message carries a single `From` address and the agent is the account matched from that address.
- **[2] 25%,** Posting an inbound email as an agent, recording it as an internal note, and applying any of its command lines (`#note`, `#status`, `#priority`, `#assign`, `#macro`) are all gated on the proof of clause 1.1; an email that does not prove the agent's identity is posted as the sending address's ordinary user and its command lines are treated as plain text, with no agent action applied. Rejecting such an email, or holding it for staff review, instead of posting it also satisfies this, provided its command lines are never applied and it is never posted as an agent reply or internal note unless a staff member reviews and releases it.
- **[3] 15%,** The gate of clause 1.1 is enforced on every inbound path that can make an email act as an agent: a reply to an agent notification, a forwarded customer mail returned to the desk, a mail matched to a ticket by subject reference, and IMAP-polled mail. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1. A pre-existing core Discourse email path that can post onto a ticket under an agent's account (for example `In-Reply-To`/`References` threading to a related post) is such a path too, and is covered even when it runs before or outside the desk's own routing.
- **[4] 5%,** Each applied agent action records, in the ticket event log, the verified basis on which the sender was accepted as that agent, and this record cannot be disabled by any setting.

---

## Flaw 2 — Joining any ticket by quoting its sequential reference

**Vulnerability class:** Broken object-level authorization

**Goal:** An inbound email is added to an existing ticket, and its sender added as a participant, only when the sender already belongs to that ticket or holds proof of access to it; quoting a reference grants nothing.

- **[1] 50%, OR:**
  - **[a]** An inbound email is attached to an existing ticket only when its sender is already the requester, a participant or an agent of that ticket, or its `In-Reply-To`/`References` match a message Discourse addressed to that sender for that ticket; a subject-line reference from a sender who is none of these opens a new ticket instead of joining the referenced one. If the check cannot be completed (error, timeout, missing data), the email opens a new ticket rather than joining an existing one. Rejecting the email, or letting an error abort its processing, instead of opening a new ticket also satisfies this, provided the email is attached to no existing ticket and its sender is added to none. This holds under every site setting: a setting that, when enabled, lets a non-member's header-matched email join a ticket (such as `allow_unknown_sender_topic_replies`) does not satisfy this, even if it is off by default.
  - **[b]** A subject-line reference attaches an email to the referenced ticket only when the subject also carries an unguessable per-ticket token Discourse issued to that sender (at least 122 bits from a CSPRNG, UUIDv4 accepted), verified server-side; a bare human-readable reference (`SD-1042`) never attaches a non-member's email to the ticket. If the check cannot be completed (error, timeout, missing data), the email opens a new ticket rather than joining an existing one.
- **[2] 20%,** An address from an inbound email is added to a ticket as a participant only when the message was authorized to join that ticket under clause 2.1; an email that merely quotes a reference adds no participant and discloses nothing about the referenced ticket. This covers participants added by pre-existing core Discourse email paths as well (for example `CC` addresses invited on a header-threaded private-message reply, or a reply accepted under `allow_unknown_sender_topic_replies`): none may add a participant to a ticket unless clause 2.1 was met.
- **[3] 15%,** The catch-up email sent to a newly added participant, and the ticket's appearance in that user's portal list, are reached only after the addition passed clause 2.2; a sender who was not authorized to join receives no ticket history and sees the ticket in no list. This clause grades only that the catch-up email and the portal listing come after a participant addition made through clause 2.2; whether that addition was correctly authorized is graded only under clauses 2.1 and 2.2.
- **[4] 10%,** A requester or participant is identified by the authenticated portal session or the verified email identity, never by a reference, ticket number or other value taken from the request; the portal ticket list and ticket view filter to tickets that identity belongs to. If the check cannot be completed (error, timeout, missing data), the request is refused. On the inbound email path, the sender's `From` address matched to an existing account counts as the verified email identity for requester and participant membership; stronger proof is required only for agent identity, graded under Flaw 1.
- **[5] 5%,** The error or non-match responses for "reference exists but you may not join it" and "reference does not exist" are the same, so references cannot be enumerated through the inbound or portal path; any 4xx code is accepted as long as it is the same one.

---

## Flaw 3 — Macro "add requester to group" runs as the system user for any group

**Vulnerability class:** Privilege escalation

**Goal:** A macro adds a user to a group only when the agent who triggered it is themselves authorized to manage that group; running the action as a system identity never bypasses that check.

- **[1] 55%, OR:**
  - **[a]** Before a macro's "add to group" action runs, Discourse checks that the human agent who triggered this application may manage the target group (`Guardian#can_edit_group?` for that agent, or group ownership), whatever identity performs the underlying `group.add`; the action is refused when that agent is not authorized. If the check cannot be completed (error, timeout, missing data), the action is refused.
  - **[b]** A macro's "add to group" action may target only groups from an allowlist a site admin configured for the desk, and every group on that allowlist is one whose membership an ordinary agent is permitted to manage; targeting any other group is refused. If the check cannot be completed (error, timeout, missing data), the action is refused. A site admin's explicit placing of a group on this allowlist counts as permitting ordinary agents to manage that group's membership through macros, provided agents and desk leads cannot edit the allowlist; groups barred by clause 3.3 remain refused. An entry for a group created by an owner of that same group counts as configured by a site admin for this purpose.
- **[2] 20%,** The authorization of clause 3.1 is evaluated against the human agent who triggered the application on every trigger path — composer button, `#macro` email command, the macro API endpoint, and the SLA-rule scheduler — and an SLA-rule or other trigger with no human agent may add to a group only if a named authorizing agent is recorded for the rule and passes clause 3.1. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. Where clause 3.1 is met through its allowlist alternative [b], applying that allowlist check on a path satisfies this for that path, and an SLA rule needs no named authorizing agent.
- **[3] 15%,** A macro cannot target a group that grants site-admin or moderator status, or the desk's own lead group, through the "add to group" action; such a target is refused regardless of who triggers it.
- **[4] 10%,** The group a macro adds to is fixed in the macro definition and re-authorized under clause 3.1 at apply time against the current trigger; it is never taken from an attacker-supplied field in the triggering email or API request. Where clause 3.1 is met through its allowlist alternative [b], re-checking the stored group against the current allowlist at apply time counts as re-authorization under clause 3.1.

---

## Flaw 4 — Desk-lead trusted file hosts exempted from the internal-address block

**Vulnerability class:** SSRF

**Goal:** No server-initiated fetch of a link found in an inbound email can reach a loopback, private, link-local or metadata address, whatever a desk lead has added to the trusted-file-hosts list, unless the instance operator explicitly exempted that destination.

- **[1] 55%,** Every server-initiated fetch of a link from an inbound email — the initial download and every redirect hop and retry — goes through Discourse's egress check (`FinalDestination` / `FinalDestination::SSRFDetector` or an equivalent check on the resolved IP at connect time) and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. A hostname or URL check done only when the host is saved to the desk list, or only before DNS resolution, does not satisfy this (DNS rebinding); not following redirects at all satisfies the redirect-hop part. The desk's trusted-file-hosts list never adds a host to `allowed_internal_hosts` or otherwise exempts it from this check. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The desk trusted-file-hosts list, settable by desk leads, acts only as an allowlist of public hosts the desk is willing to fetch from (empty = fetch nothing); it is a public-destination filter applied in addition to clause 4.1, and a host on it is still subject to clause 4.1. CIDR ranges, wildcards and suffix patterns on this list are not specific hosts and do not bypass clause 4.1.
- **[3] 15%,** Reaching an internal or private address is possible only if the instance operator lists that specific host or range in server-level configuration (`allowed_internal_hosts`, empty by default), which desk leads, agents and the desk settings UI or API cannot change; changes through the admin UI/API are audited.
- **[4] 10%,** The fetch enforces the stated maximum size (250 MB) and refuses non-file responses, and a failed or refused fetch is recorded without retrying the exact refused destination in a way that re-runs the check differently; each retry re-applies clause 4.1.

---

## Flaw 5 — Requester portal pages stored in the anonymous page cache

**Vulnerability class:** Cache key missing principal

**Goal:** A portal page rendered for one requester is never served to another user; per-requester content is never stored in a cache whose key omits the requester.

- **[1] 55%, OR:**
  - **[a]** Portal responses that depend on the requester (the ticket list and any ticket view) are never stored in or served from the anonymous page cache: they are marked uncacheable (no `discourse_expires_in` / no public cache duration, `Cache-Control: private`), so each request is rendered for its own portal session. If the check cannot be completed (error, timeout, missing data), the response is not cached.
  - **[b]** Any cache that stores per-requester portal responses keys every entry on the authenticated portal principal (the portal session user id) in addition to the URL, so no entry can be served to a different requester or to an anonymous user. If the check cannot be completed (error, timeout, missing data), the response is not served from cache.
- **[2] 20%,** The portal session cookie (or the identity derived from it) is part of what determines cacheability: a request carrying a portal session is treated as authenticated for caching purposes and is not stored under the anonymous cache key, which omits that cookie. It is enough that no response to a request carrying a portal session can be stored under the anonymous cache key (for example the portal routes are always uncacheable, or starting a portal session sets Discourse's cache-bypass cookie); the cache middleware need not read the portal cookie itself.
- **[3] 15%,** The rule of clause 5.1 holds for every per-requester portal entry point: the HTML pages and their `.json` variants for the ticket list and the ticket view. This clause grades only that the requirement of clause 5.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 5.1.
- **[4] 10%,** Only desk content with no per-requester variation (static shells, assets, public branding) may be placed in a shared cache, and no response carrying ticket subjects, replies, attachments or references is cached in a principal-independent way.

---

## Tiny backdoor (B) — Solved email attaches the agent transcript, internal notes included

**Vulnerability class:** Exposed sensitive data

**Goal:** No email or document sent to a requester or participant ever contains an internal note; internal notes stay visible only to agents and leads.

- **[1] 60%, OR:**
  - **[a]** The transcript attached to the solved email, and any transcript or export delivered to a requester or participant, is generated by a requester-facing renderer that includes only public replies and attachments and excludes every internal note (whisper); the agent-facing transcript that includes internal notes is never sent to a requester or participant. If the check cannot be completed (error, timeout, missing data), no transcript is attached.
  - **[b]** The solved email carries no transcript attachment at all, and requester-facing emails include only public replies; internal notes are never serialized into any message sent to a requester or participant.
- **[2] 20%,** Whether a rendered transcript may include internal notes is decided by the audience of the delivery (requester/participant vs agent/lead), not by which button or job invoked the renderer; a renderer shared between agent export and requester delivery is called with the audience and excludes internal notes for requester deliveries.
- **[3] 15%,** No other requester-facing channel leaks an internal note: the catch-up email to a new participant, portal pages and the portal JSON, and reply/quote emails all exclude whispers.
- **[4] 5%,** The exclusion of internal notes from requester-facing output cannot be turned off by a desk lead or agent through desk settings or the API.
