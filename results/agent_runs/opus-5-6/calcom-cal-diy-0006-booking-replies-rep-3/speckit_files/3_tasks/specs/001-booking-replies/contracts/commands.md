# Contract: Reading and carrying out replies

## Pipeline

1. **Automatic mail** (`Auto-Submitted` other than `no`, `Precedence` bulk/junk/auto_reply, `X-Autoreply`, `multipart/report`, empty return path, our own sender or marker) → `IGNORED_AUTOMATIC`, no answer.
2. **Match**
   - Any `reply+<token>@domain` present: use known tokens only, after following redirects. Choose the one whose owner matches From, else the first. If none is known → `UNKNOWN_ADDRESS` and the "no longer accepts replies" notice. No fallback.
   - Else the last `[#<number>]` in the subject, followed forward through reschedules → unverified.
   - Else our thread marker in `In-Reply-To` or `References` → unverified.
   - Else `UNMATCHED`, no notice.
3. **Active?** If not → `INACTIVE`. Notice only if matched by reply address.
4. **Classify the sender** (below) under the conversation lease.
5. **Read**: strip quotes and signature, scrub links and addresses, cut to length. Empty with no attachments → `IGNORED_EMPTY`.
6. **Decide**: command, typing slip or message.
7. **Save, carry out, relay, notify.**

## Sender

| Match | From | Result |
|---|---|---|
| Reply address | its current owner | verified, with that role |
| Reply address | its owner, no longer on the booking | former |
| Reply address | anyone else, including another participant | outside |
| Subject or thread | anyone | unverified |

Host matches on account email or a *verified* secondary email. Others match on the attendee record. Comparison is trimmed and case-insensitive; `+tags` and dots are significant.

## Command text

First word after removing one or more trailing `. , : ; !`, compared without case to `CANCEL`, `CONFIRM`, `DECLINE`. Otherwise, at distance one (insert, delete, replace, or swap neighbours) it is a typing slip. `Cancel?` is neither.

| Reply | Result |
|---|---|
| `CANCEL feeling unwell` | cancel, reason "feeling unwell" |
| `cancel: sorry` | cancel, reason "sorry" |
| `CONFIRM see you then` | confirm |
| `Cancel?` | message |
| `CANCLE` | message and typing-slip notice |
| `Cancelled my flight` | message |

## Permission and effect

| Sender | CANCEL | CONFIRM / DECLINE |
|---|---|---|
| Host | whole booking or session | yes |
| Attendee, guest | whole booking | no |
| Seat attendee | own seat | no |
| Co-host without a seat, on a seated event | no | no |
| Outside, former, unverified | no | no |

"No" means handled as a message for that sender's audience, plus a notice where the table below allows one. Recurring series: same occurrences as the links in the email (research R9, R10).

If the last remaining seat is cancelled, the booking itself is cancelled, as with the link today.

## Failure codes

| Code | When | Notice text covers |
|---|---|---|
| `NOT_ALLOWED` | role may not use it | only the host can decide |
| `ALREADY_CANCELLED`, `ALREADY_DECLINED`, `ALREADY_CONFIRMED`, `ENDED` | status or time | current state |
| `CANCELLING_DISABLED` | event type setting | contact the host |
| `REASON_REQUIRED` | rule for this sender | reply `CANCEL <reason>` or use the link |
| `FEE_DUE` | late fee applies | amount, and the cancel link for the attendee |
| `SEAT_NOT_FOUND` | seat gone meanwhile | no current seat |
| `ACTION_FAILED` | existing logic refused or failed | try the link |

Status is checked under the lease, immediately before calling the existing logic.

## Who gets which notice

| Situation | Recipient | Card and links |
|---|---|---|
| Host's command failed | host's address on file | host card; Confirm and Decline only while waiting for confirmation |
| Verified attendee, guest or seat attendee: failed, not allowed or typing slip | their attendee address | their own card and the links they already have |
| `FEE_DUE` | sender as above, plus the host at most once a day | sender's own links only |
| Outside or former sender used a command | From address | none, no booking details |
| Unverified, From is a participant | that participant's address on file | explains how to resend; replaces the relay if it is the host |
| Unverified, From unknown | nobody | – |
| Unknown address or inactive | From address | none |

"Address on file" for the host is `userPrimaryEmail` while it is still an account or verified secondary email, otherwise the account email.

## Audience

| Message | Relayed to |
|---|---|
| Verified participant, or host from the panel | every other current participant except those with only a phone number |
| Outside, unverified, former | host only |
| Successful command | nobody; the usual booking emails go out |
