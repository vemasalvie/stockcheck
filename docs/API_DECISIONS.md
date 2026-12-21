# API decisions — Tang's implementation record

Date: 21 December 2026. Basis: the supplied SRS and dashboard/simulator PDF.
Checked means implemented by Tang under the requested contract. It does not
claim Poom, Alvi or the instructor have signed off on the final report.

- [x] History ends on the latest transaction_date in the database, not today.
- [x] Seeded products are created before the history-window start (13 December
  2026 for the supplied seed). Sales are already reflected in current_stock.
- [x] DRF field-array errors and general detail errors are used consistently.
- [x] All 26 method/path operations use URLs without a trailing slash.
- [x] Simulator limits follow the PDF: demand change −100..1000, lead time
  1..365, buffer days 0..365, nonnegative stock.
- [x] Inactive simulation returns 400; an unknown product returns 404.
- [x] Admin paths are /api/admin/users and /api/admin/users/{id}, matching the
  latest checklist. Catalog edits and account/profile edits use PATCH.
- [x] A simulator product with incomplete history returns NO_FORECAST in both
  blocks, including hypothetical zero stock. Dashboard risk ordering is unchanged.
- [x] Daily sales retain historical sales from deactivated products, matching
  the PDF's all-products chart; metric cards/rows include only active products.
- [x] DEBUG=True and ALLOW_DEMO_SEED=1 are both required for seed_demo. Admin
  credentials come from environment variables loaded from the ignored .env.
- [ ] Poom and Alvi review the final API document for frontend integration.
- [ ] Instructor resolves the open questions from SRS section 10.

The last two unchecked items require those people; they cannot be self-approved
by code or tests. Backend schema and response examples are in D2_BACKEND_DESIGN.md.
