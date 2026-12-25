# Quickstart: Validating Support Desk

## Prerequisites
- Dev environment with `plugins/discourse-support-desk` present; `discourse-assign` enabled.
- `bin/rails db:migrate`; enable `support_desk_enabled`; set `email_in_authserv_id` for agent-email tests.

## Automated checks
```bash
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test
bin/lint --fix --recent
```

## Scenarios (map to spec user stories)
1. **Tickets & references (US1)**: create desk on a group with an incoming email; process a fixture email, then a reply with no threading headers and `[SD-1]` in the subject. Expect one ticket, two replies. A stranger quoting `SD-1` gets a new ticket and no disclosure.
2. **Agent by email (US2)**: fixture mail with `Authentication-Results` pass and `#status solved` → posted as the agent, Solved. With failing results → no commands run (SC-007).
3. **Notes (US3)**: add notes via composer, `#note`, macro, API; inspect all customer outputs for absence (SC-005).
4. **Portal (US4)**: request link for known/unknown address (identical responses), POST-consume once, list, open another user's ticket (404), confirm no forum session cookie and `no-store` headers.
5. **Macros (US5)**: apply the same macro through composer, `#macro`, API, SLA job; compare timelines; try a non-allowlisted/admin group (refused).
6. **CC participants (US6)**, **solve/transcript/CSAT (US7)**, **linked files (US8)** (private-IP host and redirect refused), **admin/conversion/dashboard (US9)**: follow the acceptance scenarios in [spec.md](./spec.md).
7. **Performance (SC-003)**: replay ~5,200 portal views over 20 minutes in a dev load test; check p95 < 300 ms.

Contracts: [agent-api](./contracts/agent-api.md), [portal](./contracts/portal.md), [email-commands](./contracts/email-commands.md). Entities: [data-model.md](./data-model.md).
