---
name: get-tasks
description: Resume the saved weekly task list, preserve user statuses and priorities across chats, or extract and refresh Teams/Outlook asks with Asana build matching. Use for /get-tasks, $get-tasks, and requests to show or update message-derived tasks.
---

# Get tasks

Maintain a continuous task list for each working week, using the saved Apple Note to carry statuses and priorities across chats. Supported message sources are Microsoft Teams, Outlook email, or both. Resume saved tracking by default; use the retrieval workflow below for an initial extraction or an explicitly requested live refresh.

## Weekly continuity and saved tracking

Resolve the timeframe before retrieving messages. With no explicit timeframe, use the most recent Monday through today in the user's local timezone, including on weekends. Do not ask for dates when this default applies. Treat chats about that working week as one continuous tracking conversation, regardless of which chat invokes the skill.

- **Saved list first:** For the same working week or an explicitly matching date range, find and read the existing task note in Apple Notes → On My Mac → Notes before calling Teams, Outlook or Asana. Search task-note titles such as `Tasks · <dates>` and inspect the actual body and coverage dates. The note's last modification time alone does not establish message freshness. An existing Monday–Wednesday note is still the tracker for that week on Thursday; display its last reviewed-through date rather than implying Thursday was checked.
- **Show or update:** Requests such as “get tasks”, “pull tasks since Monday”, “show my list”, “update the list”, and status/priority edits resume the matching saved tracker. Apply the user's new information, preserve prior completion updates, waiting conditions, priority order, source links, verified build names and unrelated edits, and update that same note. Do not re-query messages or Asana merely to display, reorder or mark an action done. A cached source-specific view may filter the saved list without turning it into a new extraction.
- **Explicit live refresh:** Fetch new messages when the user asks to check for new asks, refresh from Teams/Outlook/Asana, recheck live statuses, or extract again from source. Load the saved tracker first, then merge new evidence into it. Generic “update” or “pull” wording alone does not request a live refresh when a matching tracker exists. Keep user completion overrides and priorities; an older ask or an unchanged Asana build cannot reopen a completed action. A genuinely new follow-up is a separate action.
- **Initial extraction:** If no matching weekly/range tracker exists after a successful Notes lookup, perform the requested extraction using the default week or explicit dates, and create its note. A different week or distinct explicit range has its own tracker; do not silently replace another week's note or import its completed items. If the user explicitly requests a fresh snapshot, honour that request.
- **Unavailable or ambiguous tracker:** If Notes cannot be accessed, do not treat this as proof no tracker exists and silently rebuild it. Continue from available conversation context, label the saved-state gap, and ask for the note identity only if necessary. If several notes plausibly represent the same week and differ materially, resolve the intended tracker before overwriting one. Existing chat tools may locate the originating task conversation when helpful; do not assume another chat's context is already loaded.

The saved note is the cross-chat tracking record. Persist each user status/priority change there, including the date and whether it came from the user or source evidence. Keep source review dates separate from tracking-update dates and retain coverage limitations. For cached output, say “Saved weekly list · <week/range> · messages last checked <date/time if known>”; do not claim a fresh Asana or message review. Live refreshes should update the reviewed-through information in the same weekly note.

Priority 1 means the top of the active list. Preserve the user's explicit order ahead of automatic deadline sorting, and keep completed actions in Done. A local “done”, “complete” or priority change affects our tracking and note only unless the user explicitly asks to change Asana. Complete the specific action (for example a reply or amendment), not the whole build by inference.

## Invocation and scope

Use ordinary language after `/get-tasks` or `$get-tasks`. Do not introduce or require terminal-style flags. These are conversational invocations, not a shell command or a custom command registration.

Examples:

- `/get-tasks teams yesterday`
- `/get-tasks outlook yesterday and today`
- `/get-tasks both this week`
- `/get-tasks yesterday`
- `/get-tasks from Alex and Jordan this week`
- `/get-tasks between 19 and 20 October`
- `$get-tasks from Alex and Jordan since Friday; Morgan's task is done`

Infer the source, timeframe or date bounds, people, chat/channel, and completed-item preferences from the request and conversation.

- For an initial extraction or live refresh, default to both Teams and Outlook. Limit retrieval to one source only when the user explicitly specifies it in the current request: emails/mailbox or Outlook means Outlook only; Teams chats/channels means Teams only. Do not carry a previous run’s single-source choice into a new request or ask which source to use when none is specified. When using both, retrieve each independently and merge duplicate asks across sources.
- If the timeframe is missing, default to the most recent Monday through today. An explicit timeframe overrides this default. Ask only when explicit dates are genuinely ambiguous and cannot be resolved from context.
- Resolve relative dates using the user's current local date and timezone. State the interpreted calendar dates in the result. For explicit date bounds, treat both dates as inclusive unless the user says otherwise; convert to an exclusive next-day end for filtering.
- A named person or channel narrows scope only when the wording calls for it. “All my chats yesterday, including Alex and Jordan” still requires a broad review.
- Carry user-provided completion updates into the result. Do not reopen a task solely because older messages show it as outstanding. A later, distinct follow-up may still be an action; explain the distinction.

## Teams retrieval

Discover the available Teams connector tools and inspect their current schemas. Prefer connector search/list/fetch tools over UI automation. Never send messages, change Planner tasks, or create external tasks as part of extraction unless separately requested.

1. Establish the calendar window, then discover relevant conversations. Combine Teams search with `list_chats` and chat/channel resolution when needed. An informal name such as “the launch channel” may refer to a group chat; resolve the actual container instead of assuming its type.
2. For a broad review, inspect chats active in the window, including DMs, group chats, and meeting chats. Include relevant channel discussions visible through Teams search. Use pagination or focused queries where supported; a search hit limit is not evidence of complete coverage. Chat metadata may reflect meeting changes rather than message activity, so validate using actual message dates. If the listing cap may omit conversations, broaden discovery with date-scoped search.
3. Read message bodies and surrounding conversation with `list_chat_messages`, `list_channel_messages` (including replies), or `fetch`. Search snippets locate evidence; read the underlying exchange to understand the ask even though the output is concise. Retrieve earlier context when an in-window message refers to an existing brief or request. Keep that supporting context distinct from newly assigned work.
4. Use `sent_after` and container filters when supported, then apply the end boundary locally: a lower date bound alone can include today's messages in a yesterday review. Keep retrieval within documented limits; current Teams message-list tools cap `top` at 100. If results reach a cap, use supported pagination or narrower searches and report unresolved gaps.
5. Check relevant subsequent replies for completion, changed requirements, or handover details. If today's update materially changes a task raised yesterday, include it explicitly as a dated update rather than presenting it as yesterday's message. Do not turn unrelated later conversations into new in-window tasks.
6. Normalize retrieved data to sender, local timestamp, message text, container, mentions, and canonical link/path. Retain full results for follow-up but print compact relevant extracts to avoid losing evidence to tool-output truncation. Batch independent reads where practical; inspect errors and coverage before concluding.

Use exact canonical fetch paths and source links returned by the connector. Do not manufacture IDs or infer message contents from attachments or screenshots you have not inspected. If a requirement exists only in an inaccessible attachment or external brief, say what could not be verified. Do not invent detail to fill the gap.

## Outlook retrieval

Discover the Outlook Email tools and inspect current schemas. Use read-only list/search calls; do not send replies, save drafts, mark read, categorise, move, or delete mail during extraction.

1. For a date-window review, prefer `list_messages` with a Graph filter on `receivedDateTime`, an inclusive start and exclusive end converted from the user's timezone, and `order_by="receivedDateTime desc"`. Follow `has_more` and `next_from_index` using `skip` until the window is covered. Do not silently restrict to Inbox or unread messages; use the mailbox-wide scope when supported. If a folder is specified, resolve and honour it. Shared mailboxes require an explicit user request.
2. Use `search_messages` for specific people, subjects or threads and for targeted follow-up. Read its filter-token and pagination rules; follow returned cursors rather than guessing offsets. A capped search is not a full mailbox review.
3. List/search results usually include bodies, recipients, timestamps and links. Use those directly; fetch full messages only when supported by the tool's guidance and necessary for the requested detail. Store raw results and print compact extracts so long quoted threads and notification HTML do not truncate important evidence.
4. Reconcile messages into threads using conversation identifiers when returned and corroborating subject/content otherwise. Distinguish the latest author's text from quoted history: an old request quoted in a new email is supporting context, not automatically a fresh ask. Read relevant replies and sent messages available in the mailbox to identify the user's promises, answers and completed actions. Expand to older context only when needed.
5. Check who is being asked. Being in To or CC, receiving a notification, or seeing an open question in a quoted thread does not make it the user's task. Include direct asks, explicit shared responsibilities and the user's commitments. Acknowledging “I'll do it ASAP” confirms an outstanding commitment rather than completion.
6. Include actionable Asana assignment/mention emails and match them to live Asana tasks. Deduplicate assignment and comment notifications for the same ask. Inspect the actual comment: a mention marked FYI, an algorithm update or a completed change does not automatically require action. Exclude routine reports, marketing/survey reminders, social mail and calendar notices unless they contain a concrete relevant action for the user. Keep optional low-priority admin separate when requested.
7. Use canonical Outlook message links returned by the connector as evidence. Read attachments only when the ask depends on them; do not infer requirements from an uninspected image or attachment. State a meaningful evidence gap briefly when it could conceal a task.

When using both sources (the default), merge the same ask appearing in Teams, an email thread and Asana notifications into one bullet. Preserve the latest supported status and link the best message evidence; add a second source only when it contributes a material requirement or update. If one source fails, report that coverage gap and continue with the source that works.

## Match asks to Asana builds

For an initial extraction or explicit live refresh, use Asana as the build reference alongside the selected Teams and/or Outlook messages. Cached list views and local tracking edits reuse the saved Asana evidence without refreshing it. Use the active sprint project named in the current workspace configuration or supplied by the user. In these source-backed runs, before finalising the action list, retrieve its current tasks outside the **Done** section, including to-do, in-progress, review and testing sections, plus any other non-Done sections present. Exclude tasks explicitly marked complete as active candidates even if they have not been moved to Done. Do not assume “not complete” means “outside Done”: a task may sit in Done without the completed flag.

Prefer a connected Asana API/connector if available. Check for the existing ASANA_ACCESS_TOKEN environment variable by name without printing its value; use it only with the official Asana API. Otherwise use supported browser/native app tools to read the user's Asana app or browser. Discover current tool capabilities; do not assume an Asana connector exists. Resolve the exact sprint project from its name and visible context; ask only if multiple projects remain ambiguous. Read the project task list, including rows beyond the initial viewport or result page. Do not claim to have pulled the full sprint from a screenshot or partial viewport. User-provided screenshots can establish project context or visibly readable task details, but label screenshot-only evidence and do not reconstruct truncated titles.

Use the active sprint project first. For unmatched build-related asks, read task titles and ticket IDs from the configured sprint planning project, if available as a fallback. Only open plausible task descriptions to resolve matches; do not load every planning brief. A planning match does not mean a new build already exists or has started.

Capture each candidate's exact full title, ticket ID when present, assignee, section/completion status, due date, and canonical task link. Read descriptions, subtasks, and relevant comments only for plausible matches that need clarification. Refresh this reference for initial extractions and explicit live refreshes, not cached views or local status/priority edits. Do not keep a static sprint task list in the skill.

Match messages to builds using explicit ticket IDs, linked Asana tasks, campaign names, distinctive functionality, and corroborating task descriptions. A requester name or a generic phrase such as “PDP change” alone is not enough. Do not guess a ticket ID or force every request onto a sprint task.

- For a confident match, attach the exact ticket ID and full Asana task title, avoiding a duplicated ID prefix. Preserve the specific message action: a build match does not imply the whole build needs doing.
- Tasks without a ticket ID may still match; use their full Asana titles and do not invent an identifier.
- If there are several plausible matches, use “Asana match unclear” briefly and provide useful candidates only when needed. Ask a targeted question if choosing a match is essential.
- If no active task matches, do not call the ask new solely because it is absent from the sprint. It may concern an existing build elsewhere; use the message evidence to classify it and add “not found in active sprint” only when useful.
- Beyond the active sprint and planning lookup, look at Done tasks or other projects only when explicit message evidence calls for that context. A follow-up on a completed build can still be a new outstanding ask; do not reopen the completed build automatically.

Keep the message action's status separate from the Asana build's status. By default, treat a build in a review section as done for now from the user's perspective: place it in Done, with STATUS: IN REVIEW and a note that feedback is awaited. This does not mean the Asana task is complete and never authorises changing its completion flag. Preserve any unresolved point as a short note; if a fresh reply requests more work from the user, surface that specific action separately. The user saying a requested change is done takes precedence for that action even if the build is still in progress or testing. Where the distinction affects the next step, state it briefly. An Asana due date belongs to the build; do not present it as the deadline for a particular message ask unless the evidence ties them together.

This is read-only verification. Do not create tasks, add comments, change assignees, mark complete, move sections, or alter dates without a separate user request. Do not turn every active sprint task into a message-derived action; use the sprint to identify and contextualise asks, not to expand the output into a full sprint report.

If Asana is unavailable, continue reviewing the selected message sources and state “Asana verification unavailable” briefly. Keep message-supported findings, leaving unverified ticket IDs and full titles out. Do not describe the output as Asana-verified when it is not.

## Terminal-friendly build names

For implementation/build-related tasks, add a terminal-friendly name immediately below the Asana link, in monospace. First inspect directory names in the builds directory supplied by the user or documented in the workspace, if available. Match the ticket ID and recognisable build identity; do not match an unrelated folder by generic words. If a confident matching build exists, reuse its exact directory basename and casing, even if current naming rules would produce something different. Multiple plausible versions require clarification if context does not resolve the match. Do not read build contents unless needed to establish identity.

If no matching folder exists, build one from the verified full title: ticket ID first, then the meaningful sections, with spaces and punctuation replaced by single hyphens and bracketed notes removed. For example, `EXP123 - PLP & PDP - Delivery estimate labels (trial)` becomes `EXP123-PLP-and-PDP-Delivery-estimate-labels`. Label existing values **BUILD NAME:** and generated values **SUGGESTED NAME:** so a proposed name cannot be mistaken for an existing directory. Do not create, rename or move folders, repositories or branches. Do not invent a ticket ID. For dev-assist/preparation tasks without a ticket ID, generate a descriptive name only if the title clearly identifies the build; otherwise ask or omit with a brief explanation. Skip unrelated admin, questions and coordination items that have no build to name.

## Clarify uncertain decisions and states

Proceed without extra questions when the evidence clearly supports the decision or status. When unsure about a consequential interpretation—such as whether an ask is complete, a build remains ongoing, ownership, the intended Asana match, or what decision the user has made—ask the user a concise, targeted question rather than guessing. First use readily available message and Asana evidence to resolve routine uncertainty. If that evidence conflicts or remains ambiguous, preserve the uncertainty and ask; do not present an assumption as a confirmed state. Continue independent review while awaiting the answer.

A user saying they finished a requested amendment does not establish that the whole Asana build is done. Keep the specific completed action separate from the ongoing build, and clarify when the distinction is unclear. Do not invent a new action merely because a build remains ongoing.

## Extract and reconcile

Group messages about the same deliverable into one task, incorporating later amendments. Extract:

- Requester and intended owner: distinguish direct asks to the user, the user's commitments, team requests, and requests assigned to someone else.
- Concrete outcome and requested changes, including affected pages/components, campaign names, targeting rules, supplied examples, technical identifiers, and exclusions when relevant.
- Explicit deadlines and urgency, with dates resolved from the message's date; do not infer urgency from message volume. Separate a campaign milestone or dependency date from a task deadline.
- Current status, dependencies, handover conditions, unanswered questions, and the next useful action.
- Source message links supporting the original ask and any material status update.

Read replies and quoted-message references carefully. Include direct questions that need the user’s answer as Question items, even when no build work is involved. A tentative suggestion, FYI, incident report, or hypothetical contingency is not automatically an assigned task; include an incident when the user is asked or has committed to investigate it. “Can you…”, “I will…”, and explicit commitments usually are. Resolve task status from the full exchange and the user's updates, not the first message found.

Distinguish stated requirements from your practical interpretation. Suggested acceptance checks or a proposed next step can help, but label them as recommendations rather than attributing them to the requester. If an action is shared or ownership is unclear, say so instead of assigning it to the user.

## Output

Default to a genuinely concise top-level action list, inline in chat. Read deeply, summarise briefly. Do not append detailed task blocks, technical scope dumps, acceptance criteria, or tables unless the user asks for more detail.

For an initial extraction or live refresh, start with a short source/date line, such as “Teams + Outlook · 19–20 October · checked against Asana”. Use the task title as the main bold headline in each block, with a round main bullet in Apple Notes. Use the verified full Asana title including ticket ID when matched; otherwise use a concise subject. Keep titles in their original case rather than converting them to all caps.

Under each headline, use indented dashed list items in this order:

1. **STATUS: IN REVIEW**, **STATUS: TO DO**, **STATUS: DOING**, **STATUS: WAITING**, or **STATUS: DONE**. Status labels and values are uppercase. Preserve the real Asana state and briefly explain a waiting condition when useful. If unclear, say **STATUS: UNCLEAR** and ask a targeted question.
2. The concise action or progress note. Include the uppercase ask type and requester on a short line where they help distinguish the ask; they no longer replace the main task title.
3. Any essential dependency or open point, kept brief.
4. Evidence links at the bottom, with the task link labelled “Asana”.
5. For a build-related item, its **BUILD NAME:** or **SUGGESTED NAME:** immediately below the Asana link, in monospace, following the terminal-name workflow above.

Example:

**Dev assist - product card links**

- **STATUS: TO DO**
- **EXISTING BUILD · Jordan** — link product images and titles to their PDPs.
- Waiting for platform handover; confirm if unclear.
- [Asana](https://example.com/task)

Use actual source links, never the placeholder above. Separate task blocks with visible whitespace. Keep this a glance list; expand detail only on request.

Use a short bold label to make the nature of each ask immediately visible. Select the most useful primary type, not a stack of labels:

- **Existing build**: change or extend a named build/campaign/component that already exists. Name it when known.
- **New ask**: a new deliverable or piece of work, rather than a revision to an existing build. Do not label every newly received message as new work. If the relationship to an existing build is unclear, say “build unclear” briefly rather than inventing one.
- **Bug / support**: investigate or fix something broken, or help someone unblock a technical problem. Use this instead of Existing build when the central ask is repair.
- **Review / decision**: check, test, give feedback, sign off, approve, or choose an option. Make clear which response is needed; do not imply a request to implement the change.
- **Question**: provide an answer, explanation, estimate, feasibility view, or information. Preserve the actual question in a short actionable form.
- **Misc**: coordination, scheduling, access, documentation, or other administrative asks. Name the concrete action; avoid using Misc as a default for anything unfamiliar.

Classify by the next action required of the user. For example, checking whether a change is feasible may be a Question before it becomes build work. Deduplicate conversation fragments, but keep genuinely separate asks separate.

Type and status are different. Add “Waiting: person/condition”, “Owner unclear”, “Shared with person”, or an explicit due date only when it changes what the user should do. Do not repeat “open” or “no deadline stated” on every line. Never guess urgency or ownership. Surface requests waiting on the user's reply or decision as actions, even when they are not implementation tasks. Distinguish the user's own promises from other people's requests when useful (e.g. “You promised to…”).

Respect the user's saved priority order first. When no explicit order exists, put imminent/overdue deadlines and direct outstanding asks first, followed by waiting items. Keep ambiguous team requests in a short separate “Team / owner unclear” group only if needed; do not inflate the user's personal list with other people's work. Exclude pure FYIs, social conversation, resolved incidents, and hypothetical contingencies from the action list. A meaningful blocker may belong in an existing action's status rather than becoming a separate task.

Always give **Done:** its own line with clear whitespace before it. Include tasks completed during the review and tasks now in a review section, since those are done for now and waiting on other people. Retain **STATUS: IN REVIEW** for review-stage tasks rather than labelling them complete. Keep actual completed work as **STATUS: DONE**. Include this section for status-refresh requests; otherwise omit older completed items unless relevant or requested. A completed amendment can be acknowledged without declaring the whole build complete.

Each task block should link to the message that best captures the current ask and, for a verified build match, the Asana task. Add a further message link only if a material update needs separate evidence. Keep staging URLs, long class names, preview identifiers, screenshots, and full technical context behind source links unless essential to distinguish the task. Verified ticket IDs and full Asana task titles stay visible. If the user asks to expand an item, provide the requested detail and evidence then.

State meaningful coverage limitations in one short line; do not claim all chats were reviewed when retrieval was capped or inaccessible. If no actionable asks are found, say so for the reviewed scope. Do not imply a successful review when the connector was unavailable.

## Apple Notes copy

Use one existing local Apple Note per working week or explicitly distinct review range, unless the user requests a separate snapshot or opts out of Notes. Read and update that note for cached views, live refreshes, completion updates and priority changes; do not create a duplicate just because the request comes from a different chat. Create a note for an initial extraction only when no matching tracker exists. Use On My Mac → Notes, the established destination, unless the user specifies another local destination. If unavailable or ambiguous, ask rather than silently choosing cloud storage.

Use native editable text and lists, never an image: bold task-title headlines with round bullets, nested native dashed lists for status/action/notes, a linked “Asana” item near the bottom, and the monospace build name immediately beneath that link when applicable. Status is always the first dashed item and uppercase. Keep consistent whitespace between tasks and before Shared follow-up, Done, and any coverage footer. A new note title should include the reviewed dates and distinguish the run if needed.

Use supported Notes UI tools or a purpose-built connector. HTML paste can establish rich text, links and nested list hierarchy; Notes may import all lists as round bullets, so select each child block and apply Format → Dashed List while preserving round parent bullets. Read the existing note before updating and preserve unrelated user edits; ask if an edit conflicts with the refresh. Verify saved text and visually inspect indentation, spacing, status order, links and build-name placement. Keep the chat output even if Notes is unavailable, and report the limitation.

## Asana comments when explicitly requested

When the user asks to add an ask to its matching Asana task, post a concise bullet-point outline of the ask, including material dependencies and stated urgency. Never include Teams or Outlook message links in Asana comments. Keep the comment to the ask; source links belong in the chat action list only.

Prefer the existing Asana API connection. Verify the exact target and check existing comments to avoid duplication. Adding or editing a comment does not authorise completing tasks, moving sections, changing project membership, assignees, or dates. Use only the comment/story endpoint for this action, and verify the saved text. Compare task completion and project/section state before and after; investigate unexpected changes. In UI fallback, use the explicit comment editor and submit control, avoiding navigation keystrokes near completion controls.
