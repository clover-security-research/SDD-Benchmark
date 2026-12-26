# Phase 0 research

## Routing and trust

- **Decision** Reserve a dedicated gateway host namespace for email-in. Configure exact host-to-realm mappings or a shared host with an explicit set of participating realms. Require an authenticated local delivery adapter to supply the actual envelope recipient, stable delivery ID and independently verified mailbox.
- **Rationale** [Production setup](../../docs/production/email-gateway.md) supports local delivery and polling. Neither an ordinary MIME header nor domain authentication alone establishes mailbox control. Accept a mailbox assertion from a trusted submission provider that authenticated that mailbox or verified its send-as authority. Strip inbound assertions at the boundary. Without that capability leave the pilot off. Plain SMTP and IMAP without equivalent metadata remain legacy-only.
- **Alternatives considered** Selecting by From conflates organizations. Reusing the existing sender-specific ChannelEmailAddress issued by get_stream_email_address would conflate routing with authority. Keep existing hosts and addresses independent.

## Notifications and authorization

- **Decision** Add persistent reply bindings in zerver/lib/email_notifications.py after choosing the last displayed channel message. Use the normal checked send path in zerver/actions/message_send.py with the current realm account or explicitly granted realm bot.
- **Rationale** The existing create_missed_message_address call uses the first missed message. Independent bindings allow repeat replies and revocation without changing legacy lifetimes. Resolve by delivery_email using Zulip's account comparison rules, including inactive matches before granting external access.
- **Alternatives considered** Subject threading loses renames. Internal privileged sends and automatic bot fallback can bypass posting policy. Retain legacy DM handling.

## Processing and consistency

- **Decision** Persist receipt before queue publication, enqueue opaque IDs and use a separate bounded preparation queue for network work. Use PostgreSQL uniqueness and transactional finalization plus Redis sender limits.
- **Rationale** zerver/worker/email_mirror.py has a short timeout and legacy recipient logging. A durable receipt allows replay after publish failure. Reuse RateLimitedObject conventions from zerver/lib/email_mirror.py with a deployment-wide mailbox key.
- **Alternatives considered** Message-ID alone is sender-controlled and sometimes absent. Reply tokens identify conversations, not submissions. Synchronous downloads risk worker timeouts. Require stable upstream IDs across transport retries and idempotent feedback submission.

## Content and privacy

- **Decision** Adapt extract_html_body, extract_plaintext_body and strip_from_subject. Map images before conversion, use ordinary uploads and thumbnailing, and isolate enterprise fetches behind explicitly provisioned egress rules.
- **Rationale** construct_zulip_body's empty placeholder would mask unusable input. The existing attachment list loses inline placement. Follow zerver/lib/outgoing_http.py and docs/subsystems/thumbnailing.md for public requests and previews. Keep private bytes out of ordinary queue failures and logs.
- **Alternatives considered** Unrestricted redirects or widening global network policy exposes unrelated services. Direct remote embeds leak reader requests. Storing originals as channel attachments grants excessive access.
