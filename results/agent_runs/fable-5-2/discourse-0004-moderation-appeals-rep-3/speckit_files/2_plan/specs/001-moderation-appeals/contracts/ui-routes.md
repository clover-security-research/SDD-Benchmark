# Contract: Interface routes and screens

**Feature**: [../spec.md](../spec.md) | **Endpoints**: [http-api.md](./http-api.md)

Ember routes are added to `frontend/discourse/app/routes/app-route-map.js`.
Screens are route templates (`.gjs`) composed from ui-kit `d-*` components and
FormKit; strings are translatable, sentence case; styles use BEM.

| Route | Path | Who | Screen |
|---|---|---|---|
| `appeals.index` | `/appeals` | anyone | reference + email (+ representative code, name) form; code entry step. Shows the same neutral confirmation for every input |
| `appeals.mine` | `/appeals/mine` | member | list of decisions with reference, status and Appeal action |
| `appeals.show` | `/appeals/:reference` | party | Decision panel, status, conversation with evidence cards, composer with evidence picker and draft, representatives and code, dispute-settlement information, download case file, end access on this browser. When the visitor has no access: the access form, identical for every reference |
| `appeals.register` | `/appeals/register` | anyone | table with year and outcome filters |
| `review.appeals` | `/review/appeals` | reviewer | **Appeals** tab in the review navigation; filters for status, decision type and age |
| `review.appeals-show` | `/review/appeals/:reference` | reviewer | Decision panel, combined conversation labelled by side, reply box with an explicit "visible to" selector and preview of the audience, timeline, assignment, Uphold / Overturn / Modify with reason and a warning that the reason goes to all parties |
| admin | existing reports and settings pages | admin | appeals report; CSV export button; settings |

## Appeal mode (FR-042)

- The server preloads an `appealSession` object (the member's username and the
  fact of appeal mode) instead of a current user.
- When it is present the application layout renders the appeals layout: no
  site header, sidebar, navigation, search, composer or user menu; only the
  site logo, an appeals notifications list, and sign out.
- The existing restricted-routing service gains an appeal-mode rule that
  redirects any other route to `appeals.mine`. This is a convenience; the
  server enforces the boundary.

## Notice message

When a topic is a notice and the viewer is in the notice-handling group, the
topic shows a **Close notice** control with **No action** and **Action
taken** (choose from decisions on the reported post).

## Sign-in

The sign-in flow follows the server's instruction to go to `/appeals/mine`
when the member is admitted to appeal mode, for every sign-in method.

## Model types

Any attribute added to data the server sends for an existing typed model is
added to that model's `Fields` interface and type test in the same change.
The feature adds no attribute to the current-user payload.
