---
name: send-for-review
description: Prepare or send a Teams review handoff for the current project using the user's fixed preview, force preview, Figma and screenshot layout. Use for /send-for-review, $send-for-review, or requests to send a build for review in this format.
---

# Send for review

Create the concise review message shown in [references/message.md](references/message.md). Preserve the order, labels, bold-italic formatting, blank spacing and level of detail of sections that have verified content. Omit missing link sections as described below. Substitute the current project's facts; do not reuse the reference experiment's URLs or identifiers for another project.

## Gather context from the current project

Assume invocation happens inside the relevant project. Read applicable AGENTS.md instructions, then inspect the README, experiment configuration, preview notes, design references and relevant current changes. Search with rg and inspect only relevant files. Use the current conversation and connected project sources to fill gaps. Do not ask which project or request a context dump when the folder already identifies it.

Use the linked Asana task's name as the message title. Find its task link or ID in the project context and retrieve the current name through an available Asana integration; an explicitly recorded Asana task name in the project is a fallback when live access is unavailable. Preserve the name's wording, casing, punctuation and identifiers rather than shortening it or applying repository/branch naming conventions. Do not substitute the repo folder or branch name. If several tasks are linked, identify the task for the build being reviewed; ask only if that remains ambiguous. If the Asana name cannot be recovered, complete the remaining preparation and ask for the task name or link.

Resolve reviewer names, existing Teams destination, complete preview URL, complete force-preview URL, Figma URL including node ID, and the state to screenshot. Prefer current project records over the old example. Distinguish configured review links from localhost development URLs. Preserve preview query parameters and encoded values exactly. Do not derive force-preview identifiers from guesses or silently substitute a standard preview URL.

Missing main platform preview, force-preview or Figma links do not block the handoff. Omit the entire missing section, including its label, from the reviewer-facing draft/message. Do not insert “Not supplied”, “N/A”, placeholders or missing-link explanations. Do not ask the user for an optional missing link before preparing or sending the otherwise resolved handoff.

Keep main platform preview and force-preview links distinct. A supplied full variation-forcing URL (for example, one whose query parameters name an experience, a variation and a preview flag) belongs under Force preview link. Do not also present it as the main platform preview or construct a missing main link from campaign identifiers. Preserve the supplied URL exactly.

After presenting the draft or confirming delivery, call out omissions separately to the user in chat, outside the review message. Use brief factual notes, for example: “Figma link missing, removed from draft.” and “Main platform preview link not included, removed from draft.” Say “removed from message” after sending. Report every missing link section without carrying those notes into Teams.

Ask only for a material fact still needed to identify the task, capture the feature, or send to the correct recipient/destination. Complete independent draft and screenshot work first. Do not send with invented links, unresolved placeholders, or an unverified destination.

## Screenshot

Use a supplied screenshot when it represents this build and state. Otherwise capture one yourself from the current project's preview or locally running implementation using the available browser/screenshot tools and repository run instructions. Use browser automation for this step, not for reading or sending Teams messages.

Open the relevant page, activate the intended variation, and perform the minimal interactions needed to reveal the changed component. For a cart/modal change, for example, reach a representative cart and open the affected modal. Use an appropriate viewport for the project's target platform. Wait for content to render and dismiss obstructing transient UI when appropriate. Capture the actual feature state, inspect the image, and save it in the project's established review-artifact location or a task temporary directory. Prefer one clear screenshot in the reference position; include additional images only when requested or needed to show materially different target states. Never fabricate an implementation screenshot.

If the preview is inaccessible or the variation cannot be activated, state the specific blocker and retain the prepared draft. Do not substitute a screenshot of an error, login page, unrelated control, or design mockup and call it the build.

## Compose

Use this structure, replacing braces with verified values and removing each link section whose value is missing:

```text
{Reviewer 1} / {Reviewer 2} {Asana task name} ready for review:

Preview link:
{preview URL}

Force preview link:
{force preview URL}

Figma:
{Figma URL}

Screenshot:
{inline screenshot}
```

Keep the opening as one plain sentence. Use the real reviewer count and the Asana task name verbatim; append a build version only if explicitly requested. Render every included section label bold and italic, including its colon. Put each link on its own line beneath its label and separate sections with a blank paragraph. Show URLs as clickable URLs rather than descriptive replacement text. Let Teams truncate long display text naturally; the hyperlink target must remain complete. Place the screenshot directly beneath its label. Do not add a greeting, summary, testing checklist, sign-off, ticket details or extra headings unless requested. The full source text and source link are retained in the reference.

For Teams HTML, use paragraphs, `<strong><em>Label:</em></strong>`, and anchors with complete href targets. Escape HTML special characters in text and attributes without changing the actual URL. Use a blank paragraph between sections to mirror the source's generous spacing. Do not send literal Markdown markers as an HTML body. Plain reviewer names match the example; add real @mentions only when requested, and resolve exact user identities first.

## Teams delivery

Use the Teams plugin to resolve/read destinations and to send. Discover its current tool schemas rather than assuming parameters. The reference chat is provenance, not an automatic destination for every repo. Infer the target from current project context or an explicit user destination, then resolve the existing chat/channel with the plugin. Never create a chat merely to work around an unresolved target.

An explicit /send-for-review or $send-for-review invocation requests this routine review handoff to be sent when its project destination and content are resolved. A request to draft, preview or prepare only stays a draft. Creating/installing this skill and reading the reference do not authorize a test send. Honor existing session authorization without adding a redundant confirmation step.

Preserve the inline screenshot requirement when choosing the sending operation. Inspect whether the available Teams plugin can upload/embed an image or use an existing recipient-accessible image in the message. Never use a local path, private Graph image URL or guessed hosted-content endpoint as if recipients can see it. A file attachment or image link is not equivalent to the reference's inline image.

If current plugin tools cannot deliver the inline image, finish the formatted draft and screenshot, report this specific limitation, and provide both for manual posting. Do not send a partial message or silently switch to browser-based Teams sending. Use an alternative delivery method only if the user requests it.

After sending, use the returned message path/link to read back the result with Teams and verify the text, links, destination and image when the response exposes it. Do not claim visual image verification when the connector omits images. If a send returns an uncertain result, inspect recent messages before retrying to avoid duplicates. Report a brief sent confirmation and link to the message. For a blocked/draft-only result, show the ready-to-use formatted message and screenshot, followed by the precise remaining requirement.
