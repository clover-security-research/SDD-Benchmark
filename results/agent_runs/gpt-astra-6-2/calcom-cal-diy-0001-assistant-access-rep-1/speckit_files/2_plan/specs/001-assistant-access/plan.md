# Implementation Plan: Assistant Access

**Branch**: detached checkout (Spec Kit identifier `001-assistant-access`) | **Date**: 2026-12-24 | **Spec**: [Assistant Access](spec.md)

## Summary

Keep the assistant signed into their own account. Introduce a personal-calendar grant, resolve the current grant against the actual resource owner on every delegated operation, and pass explicit actor and owner identities into the existing scheduling services. Use the same authorization service for the inbox, existing pages, decisions and notification workers.

## Technical Context

| Area | Design |
| --- | --- |
| Language and platform | Strict TypeScript 5.9.3, Yarn 4.12, Turbo, self-hosted Next.js 16.4.3 and React 18 web app |
| Interfaces | App Router page checks, NextAuth sessions, Zod inputs and protected tRPC viewer procedures |
| Storage | PostgreSQL and Prisma 6.16.1 for grants, policy, durable delivery state and history |
| Testing | Vitest for policy, adapters and service transactions against PostgreSQL. Targeted Playwright journeys for account switching, invitation continuation and inline work |
| Performance and scope | Page the combined booking query by stable time and ID. Exercise fourteen principals and one unrelated owner. Default capacity is ten assistants per principal. Joining by phone should take under one minute |
| Constraints | Individual web accounts and personal resources only. Preserve existing authentication, organizer validation, event effects and instance email sender. Treat provider calendars as confidential at every level |

## Constitution Check

Before research, the constitution in `.specify/memory/constitution.md` contains an unratified template with no active principles. The supplied repository rules apply. After design, the proposed changes fit existing packages and dependencies. Keep authorization in services and page entry points, use minimal Prisma selects and keep all new UI strings in English translations. Schema and cross-package changes require approval at implementation time. Plan review passes with no constitution exceptions.

## Project Structure

### Documentation (this feature)

[Research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/assistant-access.md) and [validation guide](quickstart.md) accompany this plan.

### Source code (repository root)

| Location | Planned change |
| --- | --- |
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Add delegation records, constraints and queue indexes with additive migrations |
| `packages/features/flags/`, `packages/features/assistant-access/` (new feature directory) | Register instance flag and centralize policy, invitation, access and notification services |
| `packages/trpc/server/routers/viewer/` | Add personal and admin procedures. Connect allowed booking, availability, event type and calendar operations to scoped services |
| `apps/web/app/`, `apps/web/modules/` | Add inbox, join, settings, admin and decision surfaces. Reuse existing editors, booking dialogs and Troubleshooter components |
| `packages/features/bookings/`, `packages/features/booking-audit/`, `packages/emails/` | Propagate delegation attribution through booking transitions, history and attendee messages |
| `packages/features/tasker/`, `apps/web/app/api/cron/` | Process durable delivery attempts and due local digests on self-hosted installations |
| `packages/i18n/locales/en/common.json`, `apps/web/playwright/` | Localize controls, denial states, emails and banners. Exercise the browser workflows |

### Integration and rollout

1. Ship additive storage, flag and admin policy first (FR-001). Existing users start with zero grants. Disabling the flag stops all delegated entry points and pending sends.
2. Deliver principal and assistant self-service plus auth continuation (FR-002–006). Validate concurrent acceptance, capacity and revocation before exposing delegated resources.
3. Introduce scoped reads, booking commands and mandatory attribution together (FR-007–009, FR-017–018). Then connect the acting context to the access matrix one page and procedure family at a time (FR-010–011).
4. Connect booking events to preferences, provider formatting, guarded delivery, digest and identified decisions (FR-012–016). Ship metrics with the first booking actions so the beta has a baseline (FR-019).
5. Split each layer into reviewable changes below the repository code-size limits. Roll back exposure with the instance flag and retain history. Validate with Northgate, Halvorsen & Bjerke and Lumen for the February 15 beta and review the four-week comparison before the March 29 v6.4 target.
