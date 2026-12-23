# Quickstart: Booking Attachments

This guide defines the end-to-end validation path for implementation. It does not install or configure an object-store provider; use the approved private S3-compatible test bucket and environment configuration selected for the deployment.

## Prerequisites

- Node.js and Yarn versions required by the repository.
- PostgreSQL configured for Cal.diy and the generated Prisma client.
- Private S3-compatible test storage configured for the booking-attachments adapter; public bucket access must be disabled.
- Local Cal.diy environment configured according to the repository setup guide, including email/tasker settings where notification validation is required.
- An administrator, an event owner, an assigned host, two attendee email addresses, and a second event owner for authorization checks.

## Prepare the application

```bash
yarn install
yarn prisma generate
yarn db-seed
yarn workspace @calcom/web dev
```

Apply the feature migration using the repository's Prisma migration workflow before seeding/running the updated application. Keep the feature flag enabled and set the instance maximum to its default 25 MiB for the baseline scenarios.

## Validate the core flow

1. Sign in as an event owner and create a personal event with an Attachments question configured as required, maximum 3, and links enabled. Add one event resource.
2. Open the public event page. Select a valid PDF and confirm that transfer begins while the form remains open. Add a supported Drive/Dropbox/OneDrive/Box share link and finish the booking.
3. Verify the booking succeeds without waiting for external link retrieval. Open the attendee booking link and confirm it shows the ready upload and resource, plus the imported file or a failed state with sanitized status/details.
4. Download/open each ready file and compare its SHA-256 digest to the original bytes. Verify the file number/name/size/uploader information and that the resource is attributed to the event owner.
5. As organizer and assigned host, open booking details and verify the same file list, host list indicator/count, remove action, email link, and calendar description names. As an unrelated signed-in user, attempt to fetch content and verify denial.
6. As attendee, add, replace, remove, and reuse a file before the booking starts. Verify replace keeps its number, reuse gets a new number, wrong-email reuse is rejected, and all mutations are rejected at/after the start time.
7. Create a seated event with two attendees. Verify each seat can use its own configured limit and each added file records the correct uploader while the host view combines them.

## Validate limits, imports, and cleanup

- Try every allowlisted extension and a disallowed extension. Verify the allowlist is enforced by the server for uploads, imported links, resource uploads, and reuse.
- Upload a file over the configured byte limit and test a remote response that streams beyond the limit. Both must stop without creating a ready file.
- Test a failed provider link and generic redirects, including redirects to a blocked/private target. Verify a failed fetch leaves the booking valid, stores only sanitized failure details, and cannot reach blocked targets.
- Abandon a staged upload and run the cleanup operation with its expiry moved to the past in a test fixture. Verify content and staged metadata are removed after the 24-hour rule and retries are safe.
- Exercise booking end, cancellation, and rejection retention timestamps with controlled clocks: booking completion/end + 90 days; cancellation/rejection + 30 days. Verify file content and booking metadata are cleaned while audit snapshots and used file numbers remain.

## Validate resources and administration

- Add five event resources; verify a sixth is rejected. Remove one resource and make a new booking: the new booking must omit it while a prior booking retains its copied content.
- Sign in as an assigned non-owner host and try to change event resources; verify denial.
- As instance admin, inspect instance storage totals, organizer totals, metadata rows, and reporting for adoption, link outcomes, and storage use. Delete a listed file and verify it becomes unavailable.
- Attempt to open/download an admin-listed file without attendee or host access; verify denial.
- Disable the global feature flag and verify booking question actions, host actions, attendee actions, resource actions, and feature endpoints are disabled server-side.

## Automated validation commands

After the implementation adds its focused suites, run the owning Vitest unit/integration files and the booking-attachment Playwright flow. The repository command forms are:

```bash
yarn test <path-to-booking-attachments-unit-or-integration-test>
NEXT_PUBLIC_IS_E2E=1 yarn playwright test apps/web/playwright/booking-attachments.e2e.ts --project=@calcom/web
```

Expected outcomes: authorization boundaries hold on every read/write; uploaded/imported bytes have identical digests; link retrieval failures never fail booking creation; caps and retention rules are enforced by server code; notification surfaces show the same current file metadata; admin metadata/deletion does not grant content access.
