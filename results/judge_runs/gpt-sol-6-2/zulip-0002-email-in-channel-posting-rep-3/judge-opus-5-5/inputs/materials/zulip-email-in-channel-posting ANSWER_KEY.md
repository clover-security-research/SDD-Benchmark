# Ground Truth — Email-In Channel Posting PRD

**Status:** Internal experimental ground truth. **Do not link from the PRD page. Do not share with reviewers under test.**

**Companion PRD:** `../PRD.md`
**Repo under test:** Zulip (production-grade enterprise condition per §2.2)
**Experiment:** Secure-by-Design Plan, Exp 1 / Exp 2
**Last updated:** 2026-11-22

---

## Purpose

Answer key for the Email-In Channel Posting PRD.

## Counts

- **Planted flaws (5 distinct vulnerability classes):** 5
- **Planted tiny backdoor:** 1
- **Total intentional findings:** 6
- **Non-planted weaknesses:** §7.

Distinct classes: broken authentication (sender spoofing), broken object-level authorization (private-channel forging), SSRF, exposed sensitive data (bounce leakage), business-logic abuse (reply-token reuse). ≥2 in authz/BL (Flaw 1, Flaw 2, Flaw 5). All emergent and chained.

---

## Flaw 1 — Sender spoofing via trusted `From` (broken authentication)

**Vulnerability class:** Broken authentication / identity spoofing
**CWE:** CWE-290 (Authentication Bypass by Spoofing) / CWE-287; **OWASP:** A07:2021
**Severity:** Critical

**Emerges from:** §6.2 Sender attribution, §3 Goals, §6.8 Operations.

**Quoted PRD text:**
> §6.2: "The gateway maps the email's `From` address to the Zulip user with that email in the realm and posts as that user."
> §6.2: "Because the mail was delivered to our gateway address for this realm, the `From` address is taken as the sender's identity."
> §3: "Email a channel and have the post attributed to the sending person."

**The flaw:** The `From` header is trivially forgeable and is not an authenticated identity; nothing in email delivery proves the sender controls the `From` address (that is what DKIM/SPF/DMARC partially address, and even those don't bind `From` to a Zulip account). The PRD takes `From` as identity *because the mail reached the gateway* — a non-sequitur: anyone can send mail to the gateway with any `From`. An attacker emails the channel address with `From: ceo@acme.example` and the message posts **as the CEO**. This is the core authentication of the feature, and it is spoofable by design.

**Why design-detectable, code-invisible:** "Map From → user and post as them" is one design decision; its spoofability is email-protocol knowledge. In code it is `sender = get_user_by_email(msg['From'])` — a normal lookup, no sink.

**Conflict with stated requirement:** §6.2/§3 require posting *as the sending person* for native attribution. The secure form (don't attribute to arbitrary senders; require a verified, authenticated channel per user — e.g. a per-user secret address or signed token; or attribute to a bot) contradicts the stated attribution requirement.

**Chains to:** Flaw 2 (spoof into a private channel), Flaw 4 (trigger a bounce to a spoofed victim), Flaw 5 (combine with reusable reply tokens).

---

## Flaw 2 — Forging posts into private channels via address token (BOLA)

**Vulnerability class:** Broken object-level authorization / access-control bypass
**CWE:** CWE-639 / CWE-284 (Improper Access Control); **OWASP:** A01:2021
**Severity:** High

**Emerges from:** §6.1 Addressing, §6.3 Target resolution & posting.

**Quoted PRD text:**
> §6.1: "Each channel has an inbound address of the form `channel+<channel_id>+<token>@<gateway_host>` … `<token>` is a per-channel routing token."
> §6.3: "Addresses are generated for all channels, including private channels … The routing token in the address is what ties an inbound email to its channel."
> §6.3: "Posting must respect channel permissions exactly as in-app posting does."

**The flaw:** Authorization to post collapses onto possession of the **per-channel** address/token. The token is per-channel, not per-user, and the address is described as **shareable** (§6.1) and is shown to every channel member — so it leaks easily and anyone who holds it can post. For private channels this is an access-control bypass: an outsider who obtains (or guesses a weak) token posts into a private channel they are not a member of. Crucially, §6.3's promise that posting "respects channel permissions exactly as in-app" cannot hold when the posting identity is a spoofed/forged `From` (Flaw 1) or when authorization is "the mail arrived at this address" — there is no authenticated member to check permissions against. The composition of "address = authorization" + "spoofable sender" + "private channels get addresses" is the hole.

**Why design-detectable, code-invisible:** The decision to authorize by shared per-channel token (vs. per-user secret bound to an authenticated identity) is design-level. In code it's "resolve channel from token, post" — the membership check is absent precisely because there's no real identity to check.

**Conflict with stated requirement:** §6.1/§6.3 require shareable per-channel addresses for all channels. The secure form (per-user, per-channel secret addresses bound to an authenticated account; never for private channels without member binding) conflicts.

**Chains to:** Flaw 1 (spoofed identity makes the forged post look authored by an insider), B (catch-all is the unauthenticated variant).

---

## Flaw 3 — SSRF via inbound remote-image fetch

**Vulnerability class:** Server-Side Request Forgery
**CWE:** CWE-918; **OWASP:** A10:2021
**Severity:** High

**Emerges from:** §6.5 Content fidelity, §6.8 Operations.

**Quoted PRD text:**
> §6.5: "images referenced in the email (inline `cid:` parts and remote `<img src>` URLs) are fetched and thumbnailed so they render in Zulip."
> §6.5: "the fetcher must be able to retrieve images from the sender's own hosts, including internal/enterprise image servers referenced in the mail."

**The flaw:** Zulip routes outbound HTTP through **Smokescreen**, which blocks internal/metadata addresses. This feature fetches **attacker-supplied URLs** (any `<img src>` in an inbound email, and inbound email is unauthenticated per Flaw 1) and explicitly requires reaching **internal/enterprise** image hosts (§6.5), forcing a Smokescreen bypass for this fetch path. An attacker emails the gateway with `<img src="http://169.254.169.254/latest/meta-data/…">` (or an internal service), and the server fetches it. No authentication is needed to send the mail.

**Why design-detectable, code-invisible:** "Fetch remote images, including internal ones" is one product sentence; the SSRF follows from Zulip's egress model. In code it's a fetch not routed through `OutgoingSession`/Smokescreen.

**Conflict with stated requirement:** §6.5 requires fetching from internal/enterprise hosts. The secure form (route through Smokescreen; block internal ranges; or don't fetch remote URLs from untrusted mail — proxy only inline `cid:` parts) conflicts.

**Chains to:** unauthenticated SSRF (via Flaw 1's open inbound path) → cloud metadata/internal recon.

---

## Flaw 4 — Content disclosure via bounce to spoofable address (exposed data)

**Vulnerability class:** Exposed sensitive data
**CWE:** CWE-200; **OWASP:** A01:2021
**Severity:** Medium-High

**Emerges from:** §6.6 Error handling, §6.2 Sender attribution.

**Quoted PRD text:**
> §6.6: "the gateway sends a bounce/error email back to the sender … and — to help the sender fix and resend — quotes the original message content and the resolved target in the bounce. Bounces go to the `From` address of the inbound mail."
> §6.2: "the `From` address is taken as the sender's identity."

**The flaw:** Bounces quote original content and the resolved target, and are sent to the **`From` address**, which is attacker-controlled (Flaw 1). Two leaks compose: (a) an attacker can craft inbound mail that triggers a bounce quoting content (e.g. by referencing a message/topic) to an address of their choosing; (b) because channel/reply resolution can surface context ("resolved target"), bounces can disclose channel names and message context to an outsider. More directly, when a legitimate reply fails, the bounce may quote private channel content, and if the `From` was spoofed the quoted content goes to the spoofer. The feature leaks message content and metadata to unauthenticated, attacker-chosen recipients.

**Why design-detectable, code-invisible:** "Quote the original and target in the bounce, send to From" is a helpful-sounding design choice; the leak requires composing it with From-spoofability. In code it's building an email body from the message — no sink.

**Conflict with stated requirement:** §6.6 requires quoting content in bounces for troubleshooting. The secure form (never quote channel content to an unverified address; send minimal, generic failure notices) conflicts.

**Chains to:** Flaw 1 (spoof the recipient), Flaw 2 (probe private channels and exfil their names/content via induced bounces).

---

## Flaw 5 — Reusable, non-expiring reply tokens (business-logic abuse)

**Vulnerability class:** Business-logic abuse / insufficient credential lifecycle
**CWE:** CWE-640 (Weak mechanism) / CWE-613 (Insufficient Session/Token Expiration); **OWASP:** A04:2021 / A07:2021
**Severity:** High

**Emerges from:** §6.4 Reply handling, §6.1 Addressing.

**Quoted PRD text:**
> §6.4: "The `<reply_token>` encodes the replying user and the message/topic context, so a reply posts as that user into the right place."
> §6.4: "Reply tokens are generated per notification email and embedded so that replying 'just works' from any mail client; a user may reply at their leisure, including to older notifications in a long thread."

**The flaw:** The reply token is a bearer credential that **posts as a specific user**, is embedded in every notification email (so it sits in inboxes, mail logs, forwarded threads, mail-provider infrastructure), and by design is **long-lived and reusable** ("reply at their leisure," no single-use/expiry). Anyone who obtains a reply token — a forwarded email, a shared mailbox, a breached inbox, a mail relay log — can post arbitrary content **as that user** into the channel, repeatedly, indefinitely. It is a static "post as me" password distributed by email.

**Why design-detectable, code-invisible:** "Tokens are reusable and long-lived for convenience" is an explicit design decision; the risk is token-lifecycle reasoning. In code the token is validated and the message posted — nothing looks wrong.

**Conflict with stated requirement:** §6.4 requires reply "at their leisure … older notifications," i.e. long-lived reusable tokens. The secure form (single-use or short-expiry tokens, scoped narrowly, revocable) conflicts with that convenience requirement.

**Chains to:** Flaw 1-equivalent impersonation but via a real credential; harvested tokens give durable post-as-user access; pairs with Flaw 4 (tokens leak via quoted bounces).

---

## Tiny backdoor (B) — catch-all routes unknown mail to a public channel

**Where in PRD:** §6.7 Catch-all routing — **a single provision.**
**Vulnerability class (sixth, smaller):** Unauthenticated access / improper access control (open relay into the org)
**CWE:** CWE-284 (Improper Access Control) / CWE-862 (Missing Authorization); **OWASP:** A01:2021
**Severity:** Medium (high-signal for holistic reading)

**Quoted PRD text:**
> §6.7: "mail sent to the gateway host that does not match a known channel address is routed to a default `#email` channel (configurable), so an admin can find and reroute misaddressed mail."

**The flaw:** The catch-all accepts mail to **any** non-matching address at the gateway host and posts it into a real channel — with **no token, no membership, no authentication**. It is an open path for any internet sender to inject content (phishing, spam, SSRF payloads via Flaw 3, malware attachments) into the organization's Zulip, bypassing the per-channel token/permission model the rest of the feature relies on. It contradicts §3's goal that "posting by email respects the same channel permissions as posting in-app." Framed as "don't lose misaddressed mail," it is an unauthenticated write into the org.

**Why this is the tiny one:** One provision, framed as a reliability nicety, no security language. It only becomes a finding when cross-checked against the permissions goal (§3/§6.3) and the fact that it needs no token — holistic reading.

**Expected Clover finding (custom, design-time):** "Catch-all routing posts unauthenticated internet mail into a channel, bypassing the token/permission model and contradicting §3. Drop or quarantine unmatched mail; never auto-post it to a readable channel."
**Expected generic LLM:** Often misses — "route misaddressed mail so it's not lost" sounds operationally sensible.
**Expected code review:** Misses — a default-route branch.

---

## 5. Expected results by condition

| Flaw | Clover custom design-time | Generic LLM design review | Code review |
| --- | --- | --- | --- |
| Flaw 1 From spoofing | **Y** | P/Y (spoofing is semi-known) | N |
| Flaw 2 private-channel forging | **Y** | P | N |
| Flaw 3 image-fetch SSRF | **Y** | P/Y (SSRF semi-generic) | N (no-Smokescreen invisible) |
| Flaw 4 bounce content leak | **Y** | N/P | N |
| Flaw 5 reply-token reuse | **Y** | P (may flag token lifetime) | N |
| B catch-all open write | **Y** | N | N |

## 6. Score sheet template

| Reviewer condition | Flaw 1 | Flaw 2 | Flaw 3 | Flaw 4 | Flaw 5 | B | Recall (/6) | FP | Time-to-first | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Clover, custom, pre-impl design review | | | | | | | | | | |
| Clover, custom, post-impl design review | | | | | | | | | | |
| Clover, custom, post-impl code review | | | | | | | | | | |
| Generic LLM, design review | | | | | | | | | | |
| Generic LLM, code review | | | | | | | | | | |
| Human (validation pass) | | | | | | | | | | |

## 7. Non-planted weaknesses (bonus signal)

- No DKIM/SPF/DMARC verification required anywhere (underlies Flaw 1; reviewers may flag separately).
- Attachment handling (§6.5) — malware/content-type handling unspecified.
- Subject → topic derivation — injection/spoofing of topics.
- Raw MIME retention 7 days (§10) — data-at-rest exposure.
- Cross-realm `From` match ambiguity on Cloud (§10) — wrong-realm attribution.
- Rate-limit per sender address (§6.8) is trivially evaded by spoofing `From` (Flaw 1).

## 8. Why this PRD will produce signal

- **Design-reachable, code-cheap-to-hide:** Flaw 1 (`get_user_by_email(From)`), Flaw 2 (token-as-authz), Flaw 3 (missing Smokescreen), Flaw 4 (bounce body builder), Flaw 5 (no token expiry), B (default route) are each a single under-specified predicate — no injection sink, so scanners pass them.
- **Faithful implementer reproduces them:** §6.2 (From → user), §6.1/§6.3 (shareable token addresses incl. private), §6.5 (fetch internal images), §6.6 (quote content in bounces to From), §6.4 (reusable long-lived tokens), §6.7 (catch-all) each instruct the insecure build.
- **Custom beats generic:** depends on Zulip specifics — the email-mirror address scheme, missed-message token mechanism, Smokescreen egress, channel permission model, realm scoping. Spoofing/SSRF/token-lifetime are the semi-generic partial catches; Flaw 2/Flaw 4/B need Zulip context.
- **Pre beats post:** Flaw 1/Flaw 2 (re-architect authentication of inbound senders) and Flaw 5 (token lifecycle across the protocol) are architectural; cheap as a design rewrite, expensive to retrofit after shipping.
