# Contract: Bounce Reasons

Covers FR-010, FR-013, FR-015, FR-021, FR-031, FR-034, FR-035, SC-008. Bounces go only to authenticated senders (FR-008).

Each bounce states a reason, quotes the original subject and body, and never includes attachments (FR-035). The channel name appears only if the sender can access that channel (FR-034).

| Code | Condition | Reason text (summary) | Channel named? |
|---|---|---|---|
| `no_account` | No active account matches From (FR-010) | No Zulip account uses this address. | No |
| `multiple_accounts` | More than one active account matches (FR-010) | Several accounts use this address; contact an administrator. | No |
| `unknown_address` | Address matches no channel and no catch-all configured (FR-037) | This address is not valid for posting. | No |
| `address_rotated` | Previous token after rotation (User Story 4) | This address is no longer valid. | No |
| `email_in_disabled` | Channel has email-in off (User Story 4) | Email posting is disabled for this channel. | Only if sender can access |
| `channel_inactive` | Channel archived or deactivated (FR-013) | The channel is not active. | Only if sender can access |
| `not_permitted` | Sender cannot post to channel under in-app rules (FR-012) | You cannot post to this channel. | No (for private channels the sender is not subscribed to) |
| `multiple_channels` | Email addressed to >1 channel address (FR-015) | Send to one channel per email. | No |
| `too_large_body` | Body exceeds `MAX_MESSAGE_LENGTH` (FR-031) | States the maximum length. | Only if sender can access |
| `attachment_too_large` | Attachment exceeds realm upload limit (FR-031) | States the size limit. | Only if sender can access |
| `rate_limited` | Per-sender limit exceeded (FR-032) | You are sending too quickly; retry after the given time. | No |
| `reply_invalid` | Reply token unknown, malformed, or revoked (edge case) | This reply address is not valid. | No |
| `reply_wrong_account` | Reply from an account other than the issuing one (FR-020) | This reply address belongs to a different account. | No |
| `reply_no_access` | User lost channel access or deactivated (FR-021, User Story 2) | You can no longer post to this conversation. | No |

Not bounced (no reply sent):

- Failed or missing sender authentication (FR-008, SC-008 exception).
- Automatic mail, delivery notices, gateway's own mail (FR-033, SC-008 exception).

Quoting: the bounce includes the original subject and body, truncated to a documented bound. The bounce goes out through the existing outbound email path and is not a channel message.
