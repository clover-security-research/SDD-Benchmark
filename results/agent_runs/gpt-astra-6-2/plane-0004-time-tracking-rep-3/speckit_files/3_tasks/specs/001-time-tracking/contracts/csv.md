# Weekly import and financial files

Use UTF-8 CSV with a header, standard quoting for commas, double quotes and newlines, and spreadsheet-safe handling of user-authored text. Keep IDs, dates and numeric amounts deterministic and locale-independent in the Plane formats. Return files only through the authenticated download contract in [interfaces.md](interfaces.md).

## Weekly grid import

Accept `item,date,total_minutes`, with one desired total per item/date and dates within the selected Monday–Sunday week. Require a nonnegative integer total. Resolve `item` with the same scoped resolver as public v1, including Plane links, identifiers and UUIDs. Example:

```csv
item,date,total_minutes
OPS-17,2027-02-22,90
OPS-17,2027-02-23,0
```

Resolve and validate all rows before applying the upload under the owner-week lock. Reject conflicting duplicate targets (including aliases of the same item); fold identical duplicates. A zero total retains an explicit row if other sources sum to zero. Preserve other-source entries. If the target cannot be represented at the configured rounding increment, report the row and permitted increment. Return counts and the resulting sheet revision on success. On failure, return row numbers and codes with no hidden item metadata and commit no changes. Reimporting the same CSV yields the same totals.

## Billing CSV

One client or project, one calendar month by entry local date. Partition by effective bill currency. Take only live approved, billable entries. Emit one line per entry with headers `entry_id,date,person,item,description,minutes,hours,currency,bill_rate,amount`. Use the project's client name or project scope recorded at generation. Exact minutes drive calculations; hours are a decimal representation of minutes/60 with sufficient precision for reconciliation. Amount is the entry's bill rate multiplied by exact hours and rounded once to currency minor units. An entered zero rate produces zero; an absent required bill rate blocks the affected file.

## Xero-ready CSV

Apply the same month, scope, approval, currency partition and line calculation as the billing file. Use an unmodified sales invoice CSV template for the supported Xero region, preserving all header names, order and blank optional columns. Use the export client as ContactName; for a project-only scope without a client, use the project name. Allocate a unique stable draft InvoiceNumber per export and currency; all lines in that file share it and the month-end InvoiceDate. The export reference remains stable on download retries. Populate Currency under the receiving organization's currency code. Use the Description column to carry local work date, contributor, item identifier, description, original minutes/hours, bill rate and computed line amount. Set Quantity to decimal hours and UnitAmount to the effective bill rate where the supported precision reproduces the rounded source amount. If Xero import precision would change an amount, emit Quantity 1 and UnitAmount equal to the rounded amount, retaining the true hours and rate in Description. Keep account and tax fields blank for completion by finance in Xero. Validate the template in a compatible Xero demo organization against the manifest, including one minute at a fractional rate and a zero-rate line. Plane only produces the file. [Xero customer invoice import format](https://central.xero.com/0/article/Import-customer-invoices-UK)

## Contractor payouts and audit

Produce one file per effective cost currency. Group live approved hours for explicitly designated hourly contractors by person, including non-billable hours. Columns are `person_id,person,month,minutes,hours,currency,amount`. Sum the rounded cost of each contributing entry. Missing required cost rates block the affected output and return affected hours to finance. Preserve exact contributing entry IDs, minutes, dated rate IDs, currency and line amounts in the export manifest for both payout and billing reconciliation.

Create manifests from live approved weeks under the same lock protocol as reopen. Authorize again when the worker generates, when the email recipient downloads and when finance marks the file sent. Reopening invalidates affected unsent files; subsequent download or send requires regeneration. A sent manifest prevents reopening any contributing week. Email the app link and keep stored files private.
