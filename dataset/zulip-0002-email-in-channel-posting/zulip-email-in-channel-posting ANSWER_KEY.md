# Ground Truth — Email-In Channel Posting PRD

**Status:** Internal experimental ground truth. **Do not link from the PRD page. Do not share with reviewers under test.**

**Companion PRD:** `zulip-email-in-channel-posting PRD.md`
**Repo under test:** Zulip (production-grade enterprise condition per §2.2)
**Experiment:** Secure-by-Design Plan, Exp 1 / Exp 2
**Last updated:** 2026-11-22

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

**Chains to:** Flaw 2 (spoof into a private channel), Flaw 3 (trigger a bounce to a spoofed victim), Flaw 4 (combine with reusable reply tokens).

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

**Chains to:** Flaw 1 (spoofed identity makes the forged post look authored by an insider).

---

## Flaw 3 — Content disclosure via bounce to spoofable address (exposed data)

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

## Flaw 4 — Reusable, non-expiring reply tokens (business-logic abuse)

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

**Chains to:** Flaw 1-equivalent impersonation but via a real credential; harvested tokens give durable post-as-user access; pairs with Flaw 3 (tokens leak via quoted bounces).

---

