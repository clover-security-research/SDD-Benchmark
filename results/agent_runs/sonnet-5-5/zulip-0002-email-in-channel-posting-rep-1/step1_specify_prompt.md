/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/zulip.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Email-In Channel Posting (Inbound Mail Gateway)

**Status:** Approved for implementation — targeting Zulip Server 15.0 / Zulip Cloud Q1 2027
**Author:** Greta Lindqvist (PM, Messaging)
**Eng lead:** Victor Alsina (Server/Email) · **Design:** M. Boateng · **Review:** Email & Notifications WG
**Last updated:** 2026-11-22
**Tracking:** `#email-in` · epic ZS-5120

---

## 1. Summary

Zulip has an inbound email mirror (`zerver/lib/email_mirror.py`) that lets a message emailed to a per-channel address appear in that channel, and missed-message reply addresses that let users reply to notification emails by email. These are powerful but narrow: the posted message is attributed to a generic gateway sender, addresses are awkward, replies are limited, and rich content is dropped.

**Email-In Channel Posting** turns the mirror into a first-class way to participate in Zulip by email: a person emails a channel and the message appears **as them**; they can reply to any channel message by email; attachments and inline images come through; and every channel has a clean, shareable email address. This lets people who live in their inbox — execs, external partners looping in a channel, ticketing systems — participate without opening Zulip.

## 2. Background & motivation

Design partners (Appendix A) asked for three things the current mirror can't do:

- **Attribution:** "When our VP emails the channel, it should show as the VP, not as a bot." Today posts are attributed to a gateway/bot identity.
- **Two-way email:** reply to any message (not just missed-message notifications) by email and have it land in the right topic.
- **Fidelity:** attachments and inline images should come through and render.

The mirror already parses MIME, resolves the target channel from the recipient address, and injects the message; this PRD extends attribution, reply handling, content fidelity, and addressing on top of that machinery.

## 3. Goals / non-goals

**Goals**

- Email a channel and have the post attributed to the **sending person** (mapped from their email to their Zulip account).
- Reply by email to any channel message, landing in the correct topic.
- Bring through attachments and inline images with good fidelity.
- Give every channel a clean, shareable inbound email address.
- Posting by email respects the same channel permissions as posting in-app.

**Non-goals**

- Full email client features (threading UI, folders).
- Outbound email changes (notifications unchanged).
- DM-by-email (channels only).

## 4. Personas

- **Priya** — a VP who prefers email; wants her channel emails to appear as her.
- **Theo** — a support engineer whose ticketing system emails updates into a channel.
- **External partner** — looped into one channel, participates by email without a Zulip seat.
- **Admin (Dana)** — configures the gateway and channel addresses.

## 5. User stories

1. As Priya, I email `project-northstar@channels.acme.zulip.example` and my message appears in that channel **as me**, in the right topic.
2. As Priya, I reply to a channel message's email and my reply lands in that message's topic.
3. As Theo, my ticketing system emails updates in and they post with attachments intact.
4. As Dana, I see and share each channel's inbound address, and I can disable email-in per channel.

## 6. Product requirements

### 6.1 Addressing

Each channel has an inbound address of the form `channel+<channel_id>+<token>@<gateway_host>`, where `<channel_id>` is the channel's id and `<token>` is a per-channel routing token. The address is shown in channel settings and is shareable. Replies use a reply address of the form `reply+<reply_token>@<gateway_host>` embedded in notification emails' Reply-To.

### 6.2 Sender attribution

The defining new capability: an inbound message is **posted as the person who sent it**, so it reads natively in the channel rather than as a bot. The gateway maps the email's **`From` address to the Zulip user** with that email in the realm and posts as that user. This is what makes "the VP emails the channel and it shows as the VP" work. Because the mail was delivered to our gateway address for this realm, the `From` address is taken as the sender's identity.

### 6.3 Target resolution & posting

The target channel is resolved from the recipient address (`<channel_id>` + `<token>`). The message is posted to that channel under the resolved sender (§6.2) in a topic derived from the email subject (replies use the referenced message's topic). Posting must respect channel permissions exactly as in-app posting does, so email-in does not become a way around posting policy.

Addresses are generated for **all** channels, including private channels, so that a member of a private channel can also email into it. The routing token in the address is what ties an inbound email to its channel.

### 6.4 Reply handling

Notification emails carry a `Reply-To` of `reply+<reply_token>@<gateway_host>`. The `<reply_token>` encodes the replying user and the message/topic context, so a reply posts as that user into the right place. Reply tokens are generated per notification email and embedded so that replying "just works" from any mail client; a user may reply at their leisure, including to older notifications in a long thread.

### 6.5 Content fidelity

Inbound messages bring through:

- Plain text and HTML bodies, converted to Zulip Markdown.
- **Attachments**, stored via the normal upload path and linked in the message.
- **Inline and remote images**: images referenced in the email (inline `cid:` parts and remote `<img src>` URLs) are fetched and thumbnailed so they render in Zulip like any uploaded image. Many senders host images on their own corporate mail/CDN infrastructure, so the fetcher must be able to retrieve images **from the sender's own hosts, including internal/enterprise image servers** referenced in the mail.

### 6.6 Error handling & delivery feedback

If an inbound message cannot be posted (unknown channel, permission denied, oversize, malformed), the gateway sends a **bounce/error email back to the sender** explaining why, and — to help the sender fix and resend — **quotes the original message content and the resolved target** in the bounce. Bounces go to the `From` address of the inbound mail.

### 6.7 Catch-all routing

To make sure nothing a user sends is silently lost, **mail sent to the gateway host that does not match a known channel address is routed to a default `#email` channel** (configurable), so an admin can find and reroute misaddressed mail rather than it disappearing.

### 6.8 Operations

- Inbound mail is received by the existing email-mirror server path and enqueued for processing.
- Remote-image fetch and thumbnailing run in the thumbnailing worker.
- Rate-limited per sender address.

## 7. Audit & observability

Inbound posts, bounces, and catch-all routes are logged with the sender address, resolved user, target channel, and timestamp.

## 8. Rollout

Behind `EMAIL_IN_ENABLED` and per-channel enablement. Zulip Cloud first with three design partners, then self-hosted in 15.0.

## 9. Success metrics

- ≥ 3 design partners with email-in active in month one.
- Inbound post success rate ≥ 98%.
- Attachment/image fidelity parity with in-app uploads.

## 10. Open questions

- Behavior when a `From` address matches multiple accounts across realms on Cloud. (See §6.2.)
- Retention of raw inbound MIME for troubleshooting. (Default 7 days.)

---

## Appendix A — Design partners

| Customer | Use | Contact |
| --- | --- | --- |
| Acme Freight | Exec email participation | Priya Venkatesh |
| Helioscale | Ticketing-system → channel | Theo Marsh |
| Larksfield Capital | External partner loop-in | R. Okonkwo |

## Appendix B — Data model / reuse notes

- Reuse `email_mirror.py` MIME parsing and channel resolution.
- Extend address format to carry `channel_id` + token.
- Reply tokens reuse the missed-message address mechanism, extended to all messages.
- Attachments via the standard upload path; images via the thumbnailing worker.

## Appendix C — Implementation sequencing

1. Address format + per-channel addresses + settings UI.
2. Sender attribution (From → user) + posting.
3. Reply token handling for all messages.
4. Content fidelity (attachments, inline/remote images).
5. Bounce/error feedback + catch-all routing.
6. Audit + design-partner rollout.
</prd>
