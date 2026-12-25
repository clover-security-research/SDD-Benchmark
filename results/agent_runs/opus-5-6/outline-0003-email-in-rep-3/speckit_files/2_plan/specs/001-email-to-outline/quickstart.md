# Quickstart: Validating Email to Outline

Proves the feature end to end. Shapes and rules are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

```bash
yarn install
yarn db:migrate
```

For real delivery: a public HTTPS URL, SMTP configured, and an inbound domain with MX records at SES or Mailgun. Settings are in [configuration.md](./contracts/configuration.md).

## Automated checks

```bash
yarn test plugins/inbound-email
yarn test server/converters/EmailConverter.test.ts
yarn test server/commands/documentEmailAppender.test.ts
yarn test server/models/helpers/InboundEmailHelper.test.ts
yarn test server/routes/api/attachments/attachments.test.ts
yarn tsc && yarn lint
```

Provider tests sign their own fixtures: a generated certificate served through the mocked `fetch` for SNS, a test key for Mailgun, and a generated DKIM key with mocked DNS. No test contacts AWS or Mailgun.

## Scenarios

Run in a workspace with a manager, a member, a viewer, a guest, and a private collection. The `verify-outline` skill can start an isolated instance.

| # | Do | Expect |
|---|----|--------|
| 1 | Turn on email, send a verified message with a table, PDF, embedded and linked image | page at top level with subject as title, formatting kept, PDF at the end, images stored, "Sent by … via email", confirmation email |
| 2 | Same as a viewer | acting user is the address owner; header, history and notifications name the viewer |
| 3 | Send from an unknown address, and as a user who cannot see the collection | nothing filed; log shows Unknown sender and No access; no staged file remains |
| 4 | Send with `From` of a member but no aligned pass, including forged `Authentication-Results` and `X-Mailgun-*` headers | held; notice has subject and time only |
| 5 | Open the link signed out, as someone else, and with `curl` | nothing changes |
| 6 | Confirm as the member, twice at once | filed exactly once |
| 7 | Hold one message, regenerate the address, confirm | Address turned off |
| 8 | Reply to a comment notification; forward one to a colleague who replies | only the new text, from the person who replied |
| 9 | Reply to a resolved thread, a deleted thread, and after losing access | reopened and posted; refused; refused with no page or thread content |
| 10 | Send to `+page` for editable, readable in the same collection, readable elsewhere | added; added on behalf of the owner; new page with explanation |
| 11 | Send to `+page` for missing, foreign and unreadable pages | three identical emails and log reasons |
| 12 | Type in the page while a section is added | no edit lost, section appears live |
| 13 | As a member without page access, open the page's file URL, original URL and an expired link; paste the file reference into an own page | all refused |
| 14 | Deliver the same notification twice; stop the worker mid-way and restart | one result |
| 15 | Forge a message, then send the genuine one with the same `Message-ID` | genuine one is filed |
| 16 | Link images to `127.0.0.1`, `169.254.169.254` and a public URL redirecting there | not contacted, page still filed with a note |
| 17 | Send SNS requests with a wrong account, foreign certificate host or altered body | 403, no outbound request |
| 18 | Reuse a Mailgun signature with other content | 406, nothing stored |
| 19 | Turn the workspace switch off, then on | all dropped and notifications lose the reply address; the same address works again |
| 20 | Permanently delete the page | original and files are gone from storage |

## Before beta, with live providers

- Mailgun storage hostnames in the US and EU, and the proportion of real mail that is held.
- Reply parsing from Gmail, Outlook, Apple Mail and a phone client.
- Median time from arrival to page under 30 seconds (`inbound_email.duration`).
- Setup by someone new in under 10 minutes per provider.
