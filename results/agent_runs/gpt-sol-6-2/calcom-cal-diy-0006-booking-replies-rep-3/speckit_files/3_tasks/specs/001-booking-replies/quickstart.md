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
