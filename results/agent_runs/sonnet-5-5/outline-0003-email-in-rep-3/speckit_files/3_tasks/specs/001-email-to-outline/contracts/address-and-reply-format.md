# Contract: Address and message formats

**Collection address**: `<collection-slug>-<token>@<domain>`; token `[a-z0-9]{10}` is the last 10 characters of the local part (case-insensitive). Optional `+<page>` after the local part: `<page>` is a 10-character urlId or a full slug whose trailing 10 characters decide. Invalid or empty `<page>` files a new page.

**Reply address**: `reply+<thread-token>@<domain>`; `thread-token` per research R4. Same for every recipient of a thread. Added as the `Reply-To` header only (existing `Message-ID`, `References` and `In-Reply-To` unchanged, FR-027). Absent when the feature is unavailable.

**Confirmation email** (`InboundConfirmationEmail`): to the sender's account email; subject "Added to <collection>"; body has title, link, skipped-attachment list, and for appends the quoted paragraph above (only if the sender can read the page). Headers `Auto-Submitted: auto-generated`. Never sent for dropped or automated mail or to an inbound address.

**Page output**: title = subject (or "Untitled" default, truncated); content = sanitised HTML or text; file blocks last; append section = heading `YYYY-MM-DD — <subject>` then body. Header text "Sent by <sender> via email" (+ "not verified" marker).

**Outcome codes** (log `status`/`reason`): `filed`, `appended`, `replied`; drops `unknown_sender`, `no_access`, `address_off`, `workspace_off`, `unverified_reply`, `thread_gone`, `no_filer`, `rate_limited`, `too_large`, `empty_reply`, `collection_unavailable`; `failed` with reason.
