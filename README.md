# Luke Haines’s Skills

My personal library of reusable agent skills for everyday work, optimisation and UX.

## General

| Skill | Use it for |
| --- | --- |
| [commit](skills/commit) | Commit the changes made in the current task. |
| [director-level-edit](skills/director-level-edit) | Edit agendas, updates and messages for senior decision-makers. |
| [eli5](skills/eli5) | Switch to concise, plain-language explanations. |
| [elon-email](skills/elon-email) | Draft a three-sentence email covering the problem, solution and next step. |
| [reply-medium](skills/reply-medium) | Condense an answer while keeping the explanation needed to act. |
| [reply-minimal](skills/reply-minimal) | Reduce an answer to the essentials. |
| [reply-short](skills/reply-short) | Give the key points and actions with brief context. |
| [restate](skills/restate) | Restate the goal and problem before starting work. |

## Optimisation

| Skill | Use it for |
| --- | --- |
| [add-gitignore](skills/add-gitignore) | Apply the local Dynamic Yield scaffold’s ignore rules. |
| [build](skills/build) | Implement an experiment and validate its deployed preview. |
| [create-hybris-collections](skills/create-hybris-collections) | Generate a Shop the Look workbook from approved pairing rules and a native template. |
| [create-uat](skills/create-uat) | Build a tester-ready UAT workbook and handoff manifest. |
| [get-tasks](skills/get-tasks) | Track weekly asks from Teams or Outlook and match them to Asana work. |
| [gh-rename](skills/gh-rename) | Turn experiment titles into terminal-friendly names. |
| [run-twc-monitor](skills/run-twc-monitor) | Run and verify the competitor monitor from its own project. |
| [send-for-review](skills/send-for-review) | Prepare a Teams handoff with preview links, Figma and a screenshot. |
| [serve-triage](skills/serve-triage) | Open the live Applause triage dashboard. |
| [triage-applause](skills/triage-applause) | Match incoming Applause reports to issued UAT and triage findings. |
| [twc-figma-design](skills/twc-figma-design) | Apply the project’s current design-system guide in Figma. |

## UX

| Skill | Use it for |
| --- | --- |
| [better-accessibility](skills/better-accessibility) | Review and improve accessibility. |
| [better-colors](skills/better-colors) | Build palettes, name colour tokens and check contrast. |
| [better-interface](skills/better-interface) | Review a screen or flow across the UX disciplines. |
| [better-layout](skills/better-layout) | Improve grouping, alignment and responsive layout. |
| [better-typography](skills/better-typography) | Improve type scale, spacing, wrapping and legibility. |
| [better-ui](skills/better-ui) | Refine surfaces, icons and interface details. |
| [better-writing](skills/better-writing) | Improve product copy, labels and UI messages. |
| [break](skills/break) | Stress-test a component across reachable states. |
| [explain-interface](skills/explain-interface) | Explain how a site or effect was built. |
| [interface-review](skills/interface-review) | Review interface changes in a branch, pull request or working tree. |
| [variant](skills/variant) | Build and compare variants of a component. |

## Install

Run this from the project where you want to use the skills. Select the skills and agents you want from the prompt.

```sh
npx skills add lukehaines2/skills
```

For general skills across Codex projects, use a global install.

```sh
npx skills add lukehaines2/skills --skill eli5 director-level-edit reply-short -a codex -g
```

Install `create-uat`, `triage-applause` and `serve-triage` together for the UAT-to-triage workflow. Install `get-tasks` with `gh-rename` for Asana-matched task intake. Install the UX collection together for cross-discipline reviews.

## Work setup

The work skills use project-supplied settings and approved integrations. Give Applause triage the report repository via `APPLAUSE_REPORT_REPO` or the importer’s `--repo` flag. Hybris needs a native workbook template and approved pairing rules. The monitor and Figma skills are entry points into projects with their own runbooks or design guides. Keep workbooks, credentials, preview links and live run state in the projects that own them.

## Upstream skills

The UX collection is a snapshot of [Jakub Krehel’s skills](https://github.com/jakubkrehel/skills). Each folder includes its MIT license. [Prototype](https://github.com/mattpocock/skills/tree/main/skills/engineering/prototype) and [Video Explainer](https://github.com/petergyang/video-explainer) are available from their original authors.
