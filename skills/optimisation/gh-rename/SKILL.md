---
name: gh-rename
description: Turn long Asana or experiment titles into concise, terminal-friendly GitHub names using the user's OPTI naming convention. Use for /gh-rename, $gh-rename, or requests to apply this convention to a title.
---

# GH Rename

Convert supplied titles into readable hyphenated names and copy the result to the user's clipboard. This skill does not rename GitHub branches, repositories, issues, or Asana tasks.

## Naming convention

Use this order, omitting absent sections:

`OPTI[number]-[optional team]-[page or test identifier]-[optional platform]-[description]`

The brackets above denote placeholders; never include brackets in the output.

- Preserve the OPTI number, uppercase: `OPTI123`.
- The team identifier is optional. When supplied, put it immediately after the OPTI number and uppercase it, e.g. `CX` or `BAU`. Accept bracketed input such as `[CX]`, but remove the brackets. Do not invent a team or mistake a page acronym for a team.
- Remove parenthetical and bracketed annotations together with their contents before formatting, e.g. `(AI)`, `(clothing only)`, or `[internal note]`. Remove nested annotations in full. The recognised optional team identifier in second position, such as `[CX]` or `[BAU]`, is the exception: retain its letters as described above. Do not retain annotation text merely because it contains an acronym.
- Keep page abbreviations uppercase, e.g. `PLP`, `PDP`. Replace `&` with lowercase `and`, including between page abbreviations: `PLP-and-PDP`.
- Preserve meaningful test identifiers, e.g. `IA Test 4` becomes `IA-Test-4`. Retain the acronym and capitalise the first ordinary word in this identifier.
- Preserve a supplied platform as its own section, e.g. `Desktop` or `Mobile`.
- In the description, capitalise the first word and lowercase subsequent words: `Burger-vs-exposed-categories`. A new semantic section starts with a capital; an ordinary word boundary does not. Preserve recognised acronyms and proper product spellings where needed for meaning.
- Replace spaces and section separators with single ASCII hyphens. Replace `&` with `and`; remove quotes, brackets, and other punctuation. Use hyphens to separate words previously joined by separator punctuation, so words do not run together. Collapse repeated hyphens and trim leading/trailing hyphens. Output only ASCII letters, digits, and hyphens.
- Shorten verbose titles by removing unnecessary trailing implementation or scope wording while retaining the recognisable experiment idea. For the approved social-proofing example, remove `(clothing only) badges` and retain `Social proofing Popular This Week`. Outside bracketed annotations, retain details that distinguish the experiment and meaningful identifiers such as `IA Test 4` and `Desktop`.
- Use the input's meaningful sections to guide capitalisation. Do not force a missing page, team, or platform into the result. Ask a brief clarification only when ambiguity would materially change the name or lose important meaning.

## Approved examples

Input:
`OPTI123 - PLP & PDP - Delivery estimate labels (trial)`

Output:
`OPTI123-PLP-and-PDP-Delivery-estimate-labels`

Input:
`OPTI124 - CX - Navigation trial - Desktop - Compact menu`

Output:
`OPTI124-CX-IA-Test-4-Desktop-Burger-vs-exposed-categories`

The second example also accepts `[CX]` in place of `CX`, with the same output. If the team is absent, do not insert one:

`OPTI124-IA-Test-4-Desktop-Burger-vs-exposed-categories`

Input:
`2️⃣ OPTI125 - MULTI TOUCH - Collapsible buying guide (trial)`

Output:
`OPTI125-MULTI-TOUCH-Collapsible-buying-guide`

Remove the leading emoji marker entirely, including its embedded digit. `(AI)` is an annotation and is removed with its contents.

## Use within another skill

Whenever the user directly invokes gh-rename, copy the result automatically, including when the title has no OPTI number or the invocation is part of a larger request. Do not invent a missing OPTI number; format the remaining meaningful sections and use the same clipboard helper. A recognised leading team identifier such as `[UX]` is retained without brackets when there is no OPTI number: `[UX] - Test 1 - Bedroom collection PLP` becomes `UX-Test-1-Bedroom-collection-PLP`.

When another skill merely reuses this naming convention internally, return the name to that workflow without copying unless the user also invokes gh-rename or requests clipboard copying.

## Response

Check the optional team position, section casing, retained identifiers, and absence of spaces or special characters. Then copy the final name automatically to the macOS clipboard with the bundled helper, whether or not it starts with OPTI:

`python3 <skill-directory>/scripts/copy_name.py '<converted-name>'`

Resolve `<skill-directory>` to this skill's actual directory. Pass only the final name, without Markdown or extra whitespace. For multiple titles, pass each converted name as a separate argument; the helper copies them in input order separated by newlines. Never append a trailing newline, so pasting into Terminal does not submit the current command. Honour a user request to skip copying. If clipboard access fails, still return the name and briefly report that it could not be copied; do not claim success.

After successful copying, return the converted name in inline code and a brief `Copied to clipboard.` confirmation. For several titles, show one converted name per line in the original order.
