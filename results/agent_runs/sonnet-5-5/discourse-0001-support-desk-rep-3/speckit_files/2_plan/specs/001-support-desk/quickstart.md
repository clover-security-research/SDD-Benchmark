# Quickstart: Validating Support Desk

Run from the repo root. Follow the repo helpers (`bin/rspec`, `bin/qunit`, `bin/lint`). Contracts: [contracts/](./contracts/); entities: [data-model.md](./data-model.md).

## Prerequisites
- Dev/test database set up; `LOAD_PLUGINS=1` so the plugin loads.
- A group with an incoming email address and a lead group (spec fixtures create these).
- Enable `support_desk_enabled`; it is off by default.

## 1. Automated checks
```bash
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test
bin/rspec spec/lib/final_destination          # scoped SSRF allowance
bin/lint --fix --recent
```
Expected: all green. Run the existing email and group-inbox specs once with the setting off (`bin/rspec spec/lib/email/receiver_spec.rb`) to confirm SC-012.

## 2. Scenario validation (maps to spec user stories)
| # | Scenario | Expected |
|---|---|---|
| 1 | Send first email to a desk address | Ticket `SD-1`, New/Normal, acknowledgement subject has `[SD-1]` |
| 2 | Reply without threading headers, `sd 1` in subject, from requester | Joins `SD-1`, no new ticket |
| 3 | Same from a stranger | New ticket; nothing sent about `SD-1`; not added |
| 4 | Verified agent replies with `#status solved` + text | Posted as agent, commands stripped, Solved, agent not a participant |
| 5 | Forged agent `From` (failed verification) | Customer text, no commands run |
| 6 | Add internal note, then trigger reply, added, solved emails and portal | No note text anywhere (SC-005) |
| 7 | Portal sign-in for known vs unknown address | Identical body and timing; link single-use, 30 min; no forum account/session |
| 8 | Apply one macro via UI, email, API and SLA job | Identical ticket state (SC-009) |
| 9 | Macro group-add with non-grantable/staff group | Refused at save and apply |
| 10 | Link to trusted host (large file) | Attached to reply; loopback/metadata and redirects into them refused |
| 11 | Solve; reply on day 13 vs 15 | Reopens vs new linked ticket |
| 12 | Disable the feature | Group inbox behaves as before; portal 404 |

## 3. Portal load check (SC-004)
Seed ~1,400 solved tickets, replay ~5,200 portal views over 20 minutes using distinct sessions. Expect 95% of loads < 300 ms and a request-level assertion that no response contains another customer's reference.

## 4. Manual UI pass
As an agent open a ticket: sidebar fields, reply, note, macro, transcript export, dashboards. Check keyboard navigation and labels (FR-054).
