# Contract: Email

Decisions: [R11–R18](../research.md#email-intake), [R22–R23](../research.md#outgoing-mail). Examples use `REPLY_TO_ADDRESS = incoming+%{token}@example.com`.

## Addresses

| Purpose | Form |
|---------|------|
| Desk | `incoming+desk-halvard-support@example.com` |
| Desk, if ambiguous or too long | `incoming+desk-k3v9q2mx7a@example.com` |
| Request | `incoming+desk-halvard-support-412-<16 characters>@example.com` |
| Request, if too long | `incoming+desk-412-<16 characters>@example.com` |
| Existing reply and unsubscribe | `incoming+<token>@example.com`, unchanged |

Matching ignores case. The part before `@` is at most 64 characters.

## Incoming

| Message | Result |
|---------|--------|
| To a desk address | New request, one acknowledgement per participant |
| To a desk address, citing a genuine desk email of that desk | Comment on that request |
| To a request address with the right secret | Comment on that request |
| To a request-style address with a missing or wrong secret | Dropped, logged, no answer |
| To a desk that is disabled or does not exist | Dropped, logged, no answer |
| From a removed participant, to that request | Dropped, logged, no answer |
| To a locked request | Nothing added; automatic notice to the sender |
| Automatic reply, bounce, or the instance's own mail | Dropped, no answer |
| No single valid `From` | Dropped, logged |
| Already processed | No effect |
| Empty reply without attachments | Ignored |
| Over a rate limit | Dropped, logged, no mail |
| Temporary error | Retried up to five times, then left in the mailbox and logged as an error |

**Title**: the subject. If empty: "Request from *display name*", or "No subject". A display name that is an email address counts as empty.

**Body**: the text part, else the HTML part converted to Markdown. Replies lose quoted text and signature; opening messages keep everything.

**Attachments**: the instance's rules apply. Files left out are listed to agents.

**Verification**: only through `TRUSTED_AUTHSERV_ID`, with `dmarc=pass` for the `From` domain in the topmost `Authentication-Results` header.

## Outgoing to participants

Common headers:

| Header | Value |
|--------|-------|
| `From` | `"halvard/support" <instance sending address>` |
| `To` | One participant |
| `Reply-To` | Request address; absent if incoming mail is not configured |
| `Message-ID` | `<desk.<request>.<message>.<code>@domain>` |
| `In-Reply-To`, `References` | Earlier desk emails of the request |

| Email | Recipients | Content |
|-------|------------|---------|
| Acknowledgement | Each participant of a new request | Request number, desk's text, link to the portal start page. Not the submitted text or a sign-in link. `Auto-Submitted: auto-replied`. |
| Public message | Active participants except the author's address | The message, then the previous public message quoted. Portal link. |
| Closed or reopened | Active participants except the person who caused it | New state. Combined with the reply if both happen in one submission. |
| Locked notice | The sender | The request no longer accepts replies. `Auto-Submitted: auto-replied`. |
| Portal sign-in | An address on at least one request | Link and validity. `Auto-Submitted: auto-generated`. |

Never included: internal notes, quick action lines, labels, assignees, escalations, an agent's email address, or other participants' addresses in headers. An agent appears by display name.

Participants added by a reply or an agent get no acknowledgement; they receive the next public message.

## Agents' notification emails

These use Gitea's normal format and per-user reply address, and go only to agents.

| Reply | Result |
|-------|--------|
| To a notification about an internal note | Internal note |
| To any other notification about a request | Public reply |
| `From` is not an activated address of the account | Nothing posted; the account's owner is told by email |
| Person is no longer an agent | Nothing posted |
| Contains quick actions | Run with the agent's permissions; failures are reported to the agent by email |

Replies about ordinary issues and pull requests are unchanged.
