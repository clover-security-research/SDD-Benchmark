# Implementation Plan for Support Desk

**Feature identifier** `001-support-desk` · **Date** 2026-12-08 · **Spec** [Support Desk](spec.md)

## Summary

Ship Support Desk as a bundled, disabled-by-default Discourse plugin. Keep each ticket in its existing group PM and layer on desk policy, stable references, lifecycle, and audit history. Staff, inbound mail, the requester portal, API keys, and scheduled rules invoke common ticket services. Customer-facing mail, portal, and PDFs share an explicitly public message projection.

## Technical Context

| Area | Design |
| --- | --- |
| Language | Ruby 4.0 and Rails from Gemfile, JavaScript/Glimmer for staff UI, Rails views for the standalone portal |
| Dependencies | Discourse plugins and Service::Base, Guardian, Email::Receiver and Email::Sender, PostCreator, group inboxes, Sidekiq, existing upload storage and Workflows integration |
| Storage | PostgreSQL for ticket state and audit, existing private upload storage for copied files and PDFs, existing Redis-backed job infrastructure |
| Testing | RSpec service, request, mail, job and system specs, plus QUnit for staff UI |
| Platform | Existing Linux Discourse deployments and supported browsers, including hosted Business and Enterprise via managed hosting configuration |
| Performance | Portal p95 below 300 ms with 5,200 views over 20 minutes from a 1,400-ticket solve wave. Index membership lookups, paginate 30 at a time, batch associations, and keep mail, rendering and downloads off the request path |
| Constraints | Preserve inbox and staged identity behavior. Enforce current permissions on each customer read and download. Limit linked downloads to 250 MB and enforce site network policy at every hop |
| Scope | Staff inbox and settings, email intake and commands, customer portal, macros and SLA, files, transcripts, ratings, scoped API, events and reporting |

## Constitution Check

The constitution file contains only template placeholders. Apply the repository's AGENTS.md instructions as concrete gates. Before research, the design stayed within Discourse's plugin architecture and reused existing PMs, mail, and permissions. After design, the gates still pass. The plan calls for Guardian checks and Service::Base transactions, dedicated portal authorization, private downloads, translations and FormKit, and supported migration, lint and test workflows. API scopes use existing application extension points. No JSON:API Kit framework changes or constitution exceptions are required.

## Project Structure

```text
specs/001-support-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── interfaces.md

plugins/discourse-support-desk/
├── plugin.rb
├── app/{controllers,jobs,models,services,views}/
├── assets/javascripts/discourse/
├── admin/assets/javascripts/discourse/
├── config/{locales,routes.rb,settings.yml}
├── db/migrate/
├── lib/
├── spec/
└── test/
```

Use the bundled plugin layout exemplified by `plugins/discourse-solved`. Keep generic extension seams in core only where existing plugin hooks cannot supply the necessary control. Use existing inbox lists and topic controls, UI Kit and FormKit, translations and admin navigation. Read the appropriate migration, service, settings, admin UI, frontend and test skills during implementation.

## Implementation Design

| Area | Approach | Requirements |
| --- | --- | --- |
| Desk setup and intake | Configure desk permissions and defaults, register mail integration, allocate references transactionally, convert historical PMs in ordered batches and surface references through authorized search and inbox UI | FR-001–006 |
| Staff actions and participants | Extend ticket Guardian policy and desk-scoped whisper policy, parse verified staff commands, reuse public posting and membership services, and send invitations after commit | FR-007–009 |
| Macros and lifecycle | Use one executor for composer, mailbox, scoped API and scheduled rules. Evaluate each rule per ten-minute interval. Lock lifecycle transitions against incoming replies and auto-close | FR-010–011, FR-016 |
| Customer portal and files | Use independent portal sessions and current ticket membership, stream eligible copies via jobs, and authorize attachment requests against the corresponding public message | FR-012–014 |
| Solved and operational outputs | Use immutable solve-cycle identity, public and complete transcript rendering, signed rating actions, scoped endpoints, committed ticket events, and desk dashboards | FR-015, FR-017–018 |

Host entitlement distribution and deployment of the PDF renderer are release integration work. Validate the feature with the [quickstart](quickstart.md) and measure duplicate replies, agent clicks, portal latency, rating completion and customer isolation against SC-001–005.
