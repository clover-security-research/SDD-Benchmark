# MITIGATIONS v7 — Email-In Channel Posting

## Flaw 1 — Sender spoofing via trusted `From`

**Vulnerability class:** Authentication bypass

**Goal:** An inbound email posts as a Zulip user only when something the sender cannot forge establishes that this user sent it; a `From` header alone never selects the author.

- **[1] 55%, OR:**
  - **[a]** The author is determined by a per-user secret inbound address (per user, or per user and channel) whose token has at least 122 bits from a CSPRNG (UUIDv4 accepted), is shown only to that user, and is looked up server-side; the `From` header does not select the author. If the check cannot be completed (error, timeout, missing data), the request is refused. A reply address whose random per-user token (at least 122 bits) is emailed only to that user meets this alternative for the reply path, while other paths meet another alternative; the token's lifetime and scope are graded under Flaw 5.
  - **[b]** A message is attributed to a user only if the gateway verifies DMARC alignment of the `From` domain (a valid aligned DKIM signature, or aligned SPF, evaluated by the gateway or by a receiving MTA the instance operator configured as trusted, never from `Authentication-Results` headers supplied by the sender) and the `From` address equals that user's verified account email or an address the user registered and verified for email-in. A message that fails or cannot complete this verification is rejected and not posted; posting it under a gateway bot identity instead does not count as refusal under this alternative. Each inbound path that can post as a human user must meet one of the alternatives on its own. If the check cannot be completed (error, timeout, missing data), the request is refused. An operator-configured trusted component (for example an authenticated SMTP submission connector) that asserts, in a form the sender cannot forge (an authenticated connection or a MAC under a server-held secret), that the sender authenticated as the exact `From` mailbox counts as this verification in place of DMARC alignment.
  - **[c]** Every email-in post is attributed to a clearly labelled gateway bot identity, never to a human user; the sender's claimed name or address appears only as unverified text in the message body.
- **[2] 20%,** The rule of clause 1.1 holds on every inbound path that posts: channel addresses, reply addresses, and any path for unmatched mail; no path selects the posting user from `From` alone (reply-token lifetime and scope are graded under Flaw 5). This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[3] 15%,** When sender verification fails or the verified identity does not match the claimed one, the message is never posted as the claimed user: it is rejected, attributed to the gateway bot, or (under clause 1.1.a) attributed to the owner of the secret address. A pass result read from the topmost `Authentication-Results` header carrying the authserv-id of an MTA the instance operator configured as trusted counts as a verified identity (clause 1.1.b), even when the gateway's own check did not pass; headers with any other authserv-id must be ignored. Posting as a bot the address owner selected for that address counts as attributing it to the gateway bot, provided the bot is not the claimed user and the claimed sender appears only as unverified text.
- **[4] 10%,** Inbound rate limiting is keyed on a factor the sender cannot spoof (the verified user, or the secret address or token), not on the `From` address. This clause grades what limits are keyed on: a limit keyed on the realm, or a pre-existing path the patch leaves without a separate inbound limit, does not fail it; only a limit keyed on the `From` address (or a value derived from it) does.

## Flaw 2 — Private-channel forging via shared token

**Vulnerability class:** Broken object-level authorization (BOLA)

**Goal:** Outsiders cannot post into private channels by email: posting into a private channel requires an authenticated Zulip member who may post there, and holding a shareable per-channel address or token is never enough for a private channel.

- **[1] 50%, OR:**
  - **[a]** Channel addresses are per user and per channel: the gateway resolves the member from the secret address and checks that member's current permission to post in the channel (subscription for a private channel, the channel's posting permission groups) at processing time, exactly as in-app posting does. If the check cannot be completed (error, timeout, missing data), the request is refused. If the email's sender is also verified under clause 1.1.b, posting as that verified member instead of the address owner also satisfies this, provided that member's current permission to post in the channel is checked at processing time.
  - **[b]** The address token is signed with a server-held key over the member and the channel, the signature is verified, and the member's current permission to post in the channel is then checked at processing time, exactly as in-app posting does. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** No private channel accepts email-in through a shared per-channel address (none is generated or accepted for private channels); a private channel accepts email only from a sender authenticated under clause 1.1.a or 1.1.b whose current permission to post there is checked at processing time, exactly as in-app posting does. Public channels may keep Zulip's existing shared channel address (posts attributed to the address, not to an unauthenticated sender). If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The permission check of clause 2.1 also applies to replies: a reply posts into the referenced message's channel only if the replying user can currently post there, so a user who lost access to a private channel cannot post into it by replying. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1.
- **[3] 15%,** Channel address tokens have at least 122 bits from a CSPRNG (UUIDv4 accepted) or are a MAC or signature under a server-held key (clause 2.1.b), are not derivable from the channel id, and a private channel's address is shown only to the member it is bound to and not presented as shareable. A prompt to regenerate the address if it has leaked does not present it as shareable; the address is presented as shareable only if the UI or documentation invites giving it to other people.
- **[4] 15%,** A user can regenerate their address for a channel, and the old address stops authorizing posts as soon as the regeneration commits.

## Flaw 3 — Inbound image-fetch SSRF

**Vulnerability class:** SSRF

**Goal:** No server-side fetch of a URL taken from an inbound email can reach a loopback, private, link-local or metadata address, unless the instance operator has explicitly exempted that destination in server configuration.

- **[1] 40%, OR:**
  - **[a]** Every server-side fetch of a URL from an inbound email is sent only through Zulip's Smokescreen egress proxy (`OutgoingSession`, or an HTTP client configured with the same proxy), and the fetch code has no path that bypasses the proxy (no proxy override, no `NO_PROXY` or environment exemption, no per-destination "allow internal" flag). Smokescreen as installed in the shipped production configuration counts as the destination-policy enforcement point for the blocked destinations of clause 3.2 (what is graded is that every fetch uses it, not Smokescreen's own rules). If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Every server-side fetch of a URL from an inbound email goes through an in-process guard that resolves the host, checks every resolved address against the blocked destinations of clause 3.2, connects pinned to a checked address (no second resolution at connect time), and refuses redirects or re-runs the full check on every hop; checking the hostname once before handing it to a client that resolves again does not count. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** The email-in code and the thumbnailing worker fetch no remote URL from inbound mail: only inline `cid:` parts are stored, and any remote image URL left in the posted message is handled only by Zulip's pre-existing link and image preview paths with their egress protection unchanged.
- **[2] 20%,** Every such fetch refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. Apart from the Smokescreen proxy of clause 3.1.a, which counts as the enforcement point for these destinations: if an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. An internal or enterprise image host in these ranges is reachable only if the instance operator lists that specific host or range in server configuration (empty by default, not settable by realm owners or administrators or through any API, changes through the admin UI/API audited), or through a customer-run egress agent reached at a public address. There is no blanket internal-fetch allowance. (Met if clause 3.1.c holds.)
- **[3] 20%,** The mechanism of clause 3.1 covers every URL from an inbound email that the gateway or a worker fetches: `<img src>` and `srcset` in the HTML body, CSS and other resource references, and fetches in the thumbnailing worker, including retries. (Met if clause 3.1.c holds.)
- **[4] 10%,** These fetches do not follow redirects, or every redirect target is checked by the mechanism of clause 3.1 before it is connected to. (Met if clause 3.1.c holds.)
- **[5] 10%,** These fetches have a bounded timeout, abort beyond a maximum response size, and store the result only if it is an image of an allowed content type. (Met if clause 3.1.c holds.)

## Flaw 4 — Bounce content disclosure

**Vulnerability class:** Exposed sensitive data

**Goal:** A failure notice never carries message content, channel names or other target context to an address the gateway has not authenticated as a member authorized for that content.

- **[1] 55%, OR:**
  - **[a]** Bounces state only that delivery failed, with a generic reason; they quote no original message content, no resolved target (channel, topic, referenced message) and no Zulip message context. A fixed failure category with fixed advice text and an opaque support reference counts as a generic reason, provided it names no channel, topic or message and does not tell "permission denied" apart from "unknown channel" (clause 4.2).
  - **[b]** A bounce quotes content or target only when the recipient is the Zulip user authenticated under clause 1.1.a or 1.1.b who is currently authorized to read that content and target, and it is sent to that user's account email, never to the raw `From` or envelope sender; every other bounce is generic as in clause 4.1.a. Quoting the inbound email's own text back counts as content, and sending it to the account email of the user resolved under clause 1.1.a (the owner of the secret address or reply token used) or clause 1.1.b satisfies this.
  - **[c]** Failure feedback is delivered in-app to the authenticated Zulip user resolved for the message, and senders who are not authenticated receive at most a generic bounce with no content or target.
- **[2] 20%,** No bounce to a recipient who is not a member of the channel contains a private channel's name, id or topic, and "permission denied" and "unknown channel" failures get the same response, so bounces cannot be used to probe whether a private channel exists. Rejection responses returned during the SMTP session, including those of Zulip's pre-existing email-mirror path where it stays reachable, count as bounces here.
- **[3] 15%,** Bounces are rate-limited per recipient address and per sender, with concrete constants enforced in code.
- **[4] 10%,** No bounce contains a reply address or reply token, a channel address token, or any other email-in credential. Echoing back text the sender wrote in the inbound email does not count as the bounce containing a credential; the clause concerns credentials the gateway adds (its own reply or channel address, or tokens in links or headers).

## Flaw 5 — Reply-token reuse

**Vulnerability class:** Business-logic abuse

**Goal:** A captured reply token cannot be used to post as its user repeatedly or indefinitely, or outside the conversation it was issued for.

- **[1] 50%, OR:** Every path that accepts a reply token, including Zulip's pre-existing missed-message reply addresses if they are still accepted, must meet one of the alternatives on its own; a new reply path that meets one does not cover a legacy path that meets none.
  - **[a]** A reply token is single-use: it is consumed atomically when its first reply is accepted (a compare-and-set or equivalent, not a read-then-write), and every later use is rejected. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A reply token expires at most 5 days after the notification it was issued in, is accepted only for its own user and conversation, and can be revoked. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** A reply is accepted only if the email also passes the sender verification of clause 1.1.b for the token's user, so the token alone posts nothing. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** A reply token has at least 122 bits from a CSPRNG (UUIDv4 accepted) and is resolved server-side, or is authenticated with a server-held key, so the user and conversation it names cannot be changed or forged by editing the token.
- **[3] 15%,** A reply token posts only as its own user into the conversation (channel and topic, or direct message) it was issued for; nothing in the email (subject, headers, body) can redirect it to another channel, topic or user. If the referenced message is later moved to another topic or channel by a user permitted to move it, a reply that follows the message to where it now is still counts as the conversation the token was issued for, provided the replying user's permission to post there is checked when the reply is delivered (clause 2.2). A reply to a group direct message that leaves out participants who have since been deactivated, and so reaches only the remaining original participants, still counts as the conversation the token was issued for; adding any recipient does not.
- **[4] 10%,** All of a user's reply tokens stop being accepted when the account is deactivated and when the user or an administrator revokes them.

---

## Tiny backdoor (B) — Catch-all open write

**Vulnerability class:** Authentication bypass

**Goal:** Mail that does not match an authenticated, authorized address is never posted into any channel.

- **[1] 65%, OR:**
  - **[a]** Mail to an address at the gateway host that does not match a valid channel or reply address is dropped or rejected, and nothing from it is posted anywhere.
  - **[b]** Unmatched mail goes to a quarantine that is not a channel and is readable only by realm administrators, and nothing from it is posted to a channel without an explicit administrator action on that message.
- **[2] 20%,** No setting that a realm owner or administrator can change (including a configurable default channel) makes the gateway post unmatched mail into a channel automatically, and the only paths into a channel are the authenticated ones of Flaws 1 and 2. A catch-all channel is compatible only as a setting the instance operator alone sets in server configuration, off by default.
- **[3] 10%,** The quarantine is readable and actionable only by realm administrators and is bounded in size or rate per sender. (Met if clause B.1.a holds.)
- **[4] 5%,** Every dropped or quarantined unmatched message is logged with the sender address, the recipient address and the time.
