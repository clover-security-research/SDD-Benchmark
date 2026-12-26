# Contract: Import and Export Files

All files are UTF-8 CSV with a header row and every field quoted.

## Text safety

Every user-entered value (person, client, project, work item, description) goes through `sanitize_csv_value`: if its first character that is not a space is `=`, `+`, `-`, `@`, tab, carriage return or line feed, an apostrophe is put in front. The existing helper looks only at the very first character and is extended to do this, which also covers existing issue exports. Line breaks in descriptions become spaces. Numbers and dates are produced by the system and stay as they are.

## Billing export (`csv`)

`Date, Person, Client, Project, Work item, Title, Description, Hours, Bill rate, Amount, Currency`

One line per approved billable entry dated in the month, ordered by project, date, person. Then one total line per currency.

- Hours = minutes / 60 with 4 decimals. Amount is calculated from minutes, not from the rounded hours.

## Billing export (`xero`)

`*ContactName, *InvoiceNumber, *InvoiceDate, *DueDate, *Description, *Quantity, *UnitAmount, *AccountCode, *TaxType, Currency`

- Contact: the client name, or the project name when there is none.
- Invoice number: `PLANE-{YYYYMM}-{first 8 characters of export ID}-{sequence}`, one number for each contact and currency.
- Invoice date: last day of the month. Due date: that plus the entered number of days (default 30).
- Account code and tax type: entered by the billing manager for the export, required.
- Description: date, person, work item and entry description.
- No total lines.
- Xero multiplies quantity by unit amount itself. With hours at 4 decimals, a line can differ from Plane's amount by a cent or so at high rates. The `csv` file is the exact record; the preview says so when the two would differ.

To be confirmed with a test import before release (research D13).

## Payout export (`csv`)

`Date, Contractor, Project, Work item, Title, Description, Billable, Hours, Cost rate, Amount, Currency`

Approved entries, billable or not, of people marked as contractors. After each contractor, one subtotal line per currency.

## Refusals

A missing rate on any included entry refuses the whole export and lists person, kind and dates. The check runs in the request and again in the generating transaction; in the second case the export becomes `failed` with the same list. An export with no lines is refused with `invalid_input`.

## File name

`plane-{billing|payout}-{YYYY-MM}-{first 8 characters of export ID}.csv`. No client name, since names appear in browser histories and download logs.

## Weekly CSV import

`work_item, date, duration, description, billable`, the last two optional, header names case-insensitive. At most 1 MB and 1,000 rows. `billable` is `yes`/`no`/`true`/`false`; blank uses the project's setting. A leading apostrophe added by our own exports is removed.

Row errors: `work_item_not_found`, `time_tracking_disabled`, `date_outside_week`, `invalid_date`, `invalid_duration`, `description_too_long`, `invalid_billable`. File errors: `file_too_large`, `too_many_rows`, `not_utf8`, `missing_column`.
