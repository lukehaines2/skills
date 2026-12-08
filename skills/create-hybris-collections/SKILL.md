---
name: create-hybris-collections
description: Generate a Hybris Shop the Look pairing workbook from collection products, approved recommendation rules and a native import template. Use for collection Pair With or SHOP_THE_LOOK exports.
---

# Create Hybris collections

Require three inputs for the collection being built.

- A product list with string SKU, display title, product kind and colour. Use the configured default colour only when an explicit source colour is absent.
- The project's authoritative rules, including source categories, target-kind priority lists, accessory mappings and colour codes, size ordering, deduplication, catalog and version. Ask about ambiguous kinds or order before generating.
- An approved native Hybris workbook template, with the product tab, first data row and output columns confirmed. The template and rules are project inputs.

Read the input workbook or pasted list and limit the output to the agreed collection. Keep separate collections separate. Use the supported spreadsheet authoring tools to generate the workbook. For each source SKU, order configured accessories first, then eligible collection products by the approved category priority. Apply the configured size order where multiple products share a kind. Exclude self-pairs and deduplicate target SKUs, flagging conflicting metadata.

Use the recommendation syntax required by the project. For the colon-delimited SHOP_THE_LOOK format, confirm the expected trailing colon per pair and separate pairs with commas. Verify that catalog version, flags, source and target colours, and case match the rules. Confirm all required targets are present and each recommendation cell fits Excel’s cell-length limit.

Preserve native template parts, hidden setup tabs, validation, headers, formatting and any reference formulas. Replace only the agreed product cells. If the authoring tool loses native metadata, use a targeted OOXML patch and verify all unrelated archive members are byte-identical. Reopen the finished workbook, inspect the product sheet and confirm the source/output SKU sets and row counts. Compare to approved expected rows when supplied.

Return the validated workbook and any unresolved import assumptions. Upload to a SharePoint folder only when explicitly requested and verify that upload. Hybris import remains manual.
