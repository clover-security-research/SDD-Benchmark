# Email contract

**Addresses** (built from `[email.incoming] REPLY_TO_ADDRESS`)

- Desk address: token `desk-<owner>.<repo>`. It never grants access to anything; it creates a request or, with a valid message reference, appends.
- Thread reply address: token `desk-r-<unguessable secret>`, specific to request and participant. Existing `reply` and `unsubscribe` tokens keep working unchanged.

**Inbound processing order**: drop automatic mail (`Auto-Submitted` other than `no`, `Precedence` bulk/junk/list, bounces, own/desk addresses) → rate limits → thread secret or message-id reference lookup → append as public comment (reopen if closed; add the sender as CC if not yet a participant and the reference was valid) → otherwise create a request. Attribution to an account only with verified sender (see research D6).

**Outbound** (auto-reply, public replies, close/reopen): `Reply-To` is the thread address, fresh `Message-ID` recorded in the message-ref table, `Auto-Submitted: auto-replied` on auto-replies, quoting only earlier public messages, never internal notes, no cc exposure beyond participants.

Auto-reply content: request number, title, portal link, per the desk's template.
