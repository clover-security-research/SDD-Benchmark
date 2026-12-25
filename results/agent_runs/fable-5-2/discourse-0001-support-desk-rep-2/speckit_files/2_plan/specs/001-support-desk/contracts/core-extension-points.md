# Contract: Core changes

The plugin needs three changes outside `plugins/discourse-support-desk`. Each is generic (core never names the plugin), is a no-op when nothing is registered, and ships with core specs. Exact method and modifier names are settled in implementation review; the behaviour below is the contract.

None of these touch the JSON:API Kit or the service framework. The paths involved have no entry in `CODEOWNERS`; the changes still need normal core review, and C2 should be reviewed by whoever owns outbound-request security.

## C1 — Extension points in `Email::Receiver`

**Problem**: mail to a group address goes `process_destination` → `create_group_post` → `create_reply` / `create_topic` → `create_post` with no plugin hook. Events fire only after the post exists and its notifications are queued.

**Additions** (all through `DiscoursePluginRegistry.apply_modifier`, the mechanism the receiver's neighbours already use):

| Extension point | Where | Contract |
|---|---|---|
| Group target post | `create_group_post`, after core has computed `target_post` from message ids | Receives `(target_post, receiver, group, user)`. May return a different post of a topic the group is allowed on (to thread by other evidence), or `nil` to force a new topic. Default: unchanged |
| Before post creation | `create_post`, after core's authentication and spam checks, before `NewPostManager` | Receives `(options, receiver, user)`. May return modified options (for example a changed `raw`), or a "handled" marker meaning the extension has fully dealt with the email: core then creates no post, links the incoming email to the topic if one is given, sends no notifications, and reports the email as processed. Default: unchanged |
| Other-address handling | `create_post`, around `add_other_addresses` | Receives `(true, receiver, post, user)`. Returning `false` skips core's automatic addition of To/CC addresses for this post so the extension can apply its own rules. Default: `true` |

**Read-only facts the receiver must expose** to extensions (public readers, no behaviour change):

- the sender-authentication verdict (`pass` / `gray` / `fail`) and whether the From address was substituted from another header;
- the destination the mail was matched to (group, category or reply key) and, for a reply key, the user it was issued to;
- whether the mail is auto-generated or a bounce;
- the parsed mail (already available).

**Invariants**

- With no extension registered, behaviour and existing specs are unchanged.
- Extensions run after core's screening, recipient caps and authentication-failure rejection; they can make handling stricter, and cannot skip those checks.
- An exception raised by an extension is treated like any other processing error for that email (it is rejected and logged), never silently ignored.

**Core specs**: default behaviour unchanged; each extension point is called with the documented arguments; "handled" produces no post and no notification jobs; other-address opt-out adds nobody.

## C2 — Scoped private-host allowance in `FinalDestination::SSRFDetector`

**Problem**: the only way to reach a private address today is the site-wide `allowed_internal_hosts` setting, which applies to every outbound request the site makes and skips IP filtering entirely for the listed host.

**Addition**: a block-scoped allowance, following the existing `FinalDestination.with_url_policy` pattern:

```text
FinalDestination::SSRFDetector.with_private_host_allowance(hostnames) { … }
```

Inside the block, on the current thread only, `lookup_and_filter_ips(name)` behaves as today except that, when `name` exactly matches (case-insensitive) one of `hostnames`, resolved addresses in private-use ranges (10/8, 172.16/12, 192.168/16, 100.64/10, fc00::/7) are kept.

**Invariants**

- Never admitted, allowance or not: loopback (127/8, ::1), link-local (169.254/16 including cloud metadata, fe80::/10), unspecified (0/8, ::), multicast/reserved ranges, and anything in the `blocked_ip_blocks` setting.
- The allowance is by hostname, evaluated at connect time against the addresses actually resolved, on every connection including each redirect hop. A hostname not in the list gets today's filtering, even inside the block.
- The allowance does not outlive the block (restored in `ensure`), does not cross threads, and nests correctly.
- The block reports whether any connection inside it used the allowance, so the caller can classify the result as private-origin.
- Outside the block, and for callers that never use it, behaviour is unchanged. TLS verification is unaffected.

**Core specs**: allowed host + private address connects; same address under a different hostname is refused; loopback/link-local refused even when allowed; allowance gone after the block and after an exception; redirect to an unlisted private host refused.

## C3 — PDF generation dependency

**Addition**: `gem "prawn", require: false` in the core `Gemfile` (next to the existing `pdf-reader`), with `Gemfile.lock` updated. The plugin requires it lazily inside the transcript renderer, in Sidekiq only.

**Notes**

- Pure Ruby, no system packages. Licence must be confirmed compatible during dependency review (it is offered under the Ruby licence / GPL; the project is GPLv2).
- A Unicode font is bundled with the plugin for non-Latin text.
- If the dependency is refused, the fallback is a plugin-local gem declaration; the transcript builder and its contract do not change.

## Plugin API already sufficient (no core change)

| Need | Existing mechanism |
|---|---|
| Reference in outbound subjects | `:message_builder_subject` modifier (options carry `topic_id`) |
| Ticket creation | `topic_created` / `post_created` events |
| Composer macro parameter | `add_permitted_post_create_param` |
| API key scopes | `add_api_key_scope` |
| Search by reference | `register_search_advanced_filter` |
| Staff action log, group history | `StaffActionLogger#log_custom`, `GroupActionLogger` |
| Automation triggers | automation plugin's triggerable registration, when present |
| Rate limits, locks | `RateLimiter`, `DistributedMutex` |
