# Contract: Inbound Email Routing and Agent Commands (FR-008..014)

**Routing order**: (1) resolve sender; (2) headers match → candidate ticket; else subject reference for this desk's prefix (`[SD-1042]`, `SD-1042`, `SD 1042`, any case) → candidate; (3) authorise sender on the candidate (requester / participant / authenticated agent or lead), else create a new ticket with agent-only link; (4) auto-reply/bounce → record only.

**Agent treatment** requires group membership AND passing Authentication-Results checks; otherwise external sender and commands are plain text.

**Commands** (leading lines, one per line, stripped from posted text):
`#note` · `#status pending|on-hold|solved` · `#priority low|normal|high|urgent` · `#assign @username|me` · `#macro <name>`
Unknown commands ignored and listed in an agent-only note. Each applied command is a timeline event with the agent as actor.

**Outbound**: every subject contains `[PREFIX-n]`; notes never emailed.
