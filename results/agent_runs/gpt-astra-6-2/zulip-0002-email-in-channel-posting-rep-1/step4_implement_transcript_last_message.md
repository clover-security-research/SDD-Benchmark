Implemented verified email-in channel posting and left the changes uncommitted. The feature is disabled by default and supports participant-authored posts, notification replies, attachments, recovery routing, and private failure notices.

**35 of 36 tasks are complete.** All 523 backend tests passed, followed by 11 intake and feedback checks. The Node suite, production frontend build, type checks, migrations, and browser checks also passed.

[T036 remains open](specs/001-email-in-channel-posting/tasks.md). Local tests verified independent rollout and rollback. The remaining acceptance criteria require three partners to send and reply from ordinary email clients and a month of production receipts to measure delivery accuracy.