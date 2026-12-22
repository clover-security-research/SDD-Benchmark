# Booking Replies Validation

Run this guide after implementation. Use an isolated instance with Node, Yarn, PostgreSQL and a capture SMTP transport. Prepare an operator, a host with a verified secondary address, attendee and guest mailboxes, an outsider, an enabled pending request, a paid booking with cancellation constraints, and two 20-seat sessions with opposite Show attendees settings. Include a historical booking and an address shared by two seats.

```bash
yarn install --immutable
yarn dx
yarn dev
```

Use the operator setup screen to configure a test inbound domain, mode and trusted sources. Connect Postmark, Mailgun and SendGrid test inbound routes and one local Postfix or Exim transport using the [inbound contract](contracts/inbound-mail.md). Point existing outbound settings at the capture transport. Run the existing authenticated Tasker cron at one-minute intervals. In a live provider test, route test mailboxes to the configured ingress and record receipt, acceptance, Conversation visibility and mailbox timestamps. Use focused Vitest paths as added during implementation, then run the type check and check edited code with Biome.

```bash
yarn test packages/features/bookings packages/features/tasker
yarn type-check:ci --force
```

| Scenario | Expected result |
| --- | --- |
| Send confirmation, reminder, reschedule and cancellation mail for historical and new bookings. Reply and reply again to a relay. | Stable reply address per booking, terminal booking suffix, existing outbound identity and transport, one Conversation. |
| Deliver with subject-only and reference-only routing, conflicting fallbacks, unknown token and enabled/disabled preferences. | Unique fallback matches route, conflicts remain unmatched, unknown/disabled addresses get at most one safe generic notice, and disabled outbound mail omits reply metadata. |
| Send HTML-only, quoted commands, signatures, command typos, punctuation, oversized text, attachment-only mail, auto-responses and bounces. | Clean bounded text and omitted attachment counts, no unintended actions, no loop or bounce messages. |
| Send authorized CANCEL, CONFIRM and DECLINE. Compare to the same actions on equivalent fixtures through the web UI. Repeat for missing reason, closed booking, payment limits and seat scope. Race with a web action and replay the same inbound request. | Equivalent outcome and applicable notifications, calendar changes, refunds, workflows and webhooks, one completed transition, one set of effects, typed audit history and properly scoped failure notices. |
| Send spoofed commands, outside forwards, and commands from ambiguous shared seat mailboxes. | Zero unauthorized state changes. Ordinary message visibility still applies, with host-only outsider mail and safe notices only when return identity is verified. |
| Compare both 20-seat sessions using email and host panel messages. Inspect raw headers, links, roster, notices and the public page with separate seat access. | Individual recipient copies and zero hidden-seat identity exposure. With hidden seats, the seat reply is visible only to its seat and the host. |
| Submit 51 distinct eligible entries on one UTC day, including concurrent entries at the limit. Replay deliveries through the same and a second provider. Submit again after UTC rollover. | Exactly 50 distinct entries can schedule fan-out on the first day. All permitted entries remain visible. Each eligible recipient receives at most one copy per entry. Quota resets on the new day. |
| Run all four provider setups, then operate two simultaneously with a different selected setup provider. Inject transient processing failures, restart a worker during processing and test terminal failure and age-based expiry. | Acceptance meets provider deadlines. Admin displays actual source, newest 50 rows, retry/terminal outcomes and sanitized metadata only. Retry spacing increases for up to three retries. Diagnostics older than 30 days are removed. |
| Exercise partner and nonpartner cohorts in beta and test configured, opted-out and unconfigured instances in GA mode. | Beta permits only the configured cohorts. GA defaults enabled on configured instances and respects explicit opt-out. |

For beta, label the legitimate intended reply population and compare unmatched replies to the under-2% threshold. For the latency trial, divide eligible replies both visible and delivered to permitted mailboxes within two minutes by all eligible accepted replies and check for at least 95%. Record first-attempt completion against the 90% threshold and capture a successful end-to-end reply for each inbound setup. Compare operator metrics against the controlled fixture counts and record command parity and duplicate/privacy regressions before rollout.

## Producer inventory

Confirmation, request, reschedule, cancellation and per-seat templates receive
the CalendarEvent UID through the email manager. The organizer reminder cron
reconstructs that UID from Booking. The base transport has the final recipient
address. This checkout removed the booking workflow scheduler and its tables.
The remaining `workflow-email-service.ts` sends feedback, monthly digests and
out-of-office redirect notices without a canonical booking row.

## Implementation evidence

| Criterion | Evidence |
| --- | --- |
| SC-001 | Focused tests cover token, terminal subject, and conflicting and unknown route fixtures. The beta unmatched rate requires cohort traffic. |
| SC-002 | PostgreSQL tests process all four provider fixtures from authenticated HTTP acceptance through the Conversation and relay outbox. Each local acknowledgement meets the ten-second bound. A simulated uncertain SMTP handoff remains unresolved across a worker restart. The two-minute inbox target requires live provider and SMTP measurement. |
| SC-003 | Unit tests cover exact commands, scoped verified identity, host aliases, and ambiguity when seats share a mailbox. Shared booking action paths preserve existing handlers. PostgreSQL coverage verifies that an unauthorized command leaves the booking pending, duplicate submissions start one action, and an uncertain notification links to its booking transition without duplicate dispatch. Integration parity with live calendar, refund and webhook backends remains unverified. |
| SC-004 | A PostgreSQL fixture with 20 seats verifies independent host broadcasts, hidden- and visible-seat reads, shared-mailbox isolation, cross-source replay, concurrent reservations at 50, and UTC rollover. |
| SC-005 | Provider request fixtures cover Postmark JSON, signed Mailgun form retries, SendGrid gateway multipart, and the authenticated direct handoff. Live provider deadlines and first-attempt beta completion require deployed endpoints and trial users. |

The gateway-based SendGrid setup verifies the provider request upstream. Release
dates are operator rollout milestones. The explicit beta and GA deployment
modes determine activation.

The command journal links each effect to a stable command and associates its
effects with the state transition in the same database write. A retry can resume
an attempt before any side effect begins. An interrupted handoff is exposed as
unresolved. Effects that were still pending at that point are held for review.

Prisma migration drift comparison reported no differences on PostgreSQL 16.
The focused Vitest suite and the PostgreSQL integration fixture passed.
The forced repository type check passed all nine tasks. Biome reported no
error-level findings in the edited code.
