# Luke Haines’s Skills

Agent skills I use to take work from brief to tested release, with evidence at each step and a person approving the decisions that matter.

![Bug report dashboard showing four reports with recommended actions, one already approved](docs/triage-dashboard.png)

*The review dashboard from [triage-test-reports](skills/triage-test-reports), shown with sample data.*

## Start with these three

- **[triage-test-reports](skills/triage-test-reports)** turns incoming bug reports into a local review dashboard. It matches each report to the test script it came from, recommends a decision and waits for a person to make it. Includes Python tooling and tests.
- **[create-uat](skills/create-uat)** writes a tester-ready UAT workbook from the code and brief, then records exactly which version testers were given.
- **[build](skills/build)** implements an experiment from its brief and design, and keeps local checks separate from what was proven on the deployed page.

## All skills

| Skill | Use it for |
| --- | --- |
| [build](skills/build) | Implement an experiment and validate its deployed preview. |
| [move-left](skills/move-left) | Fix a bug and prove the regression check fails without the fix. |
| [create-uat](skills/create-uat) | Build a tester-ready UAT workbook and handoff manifest. |
| [triage-test-reports](skills/triage-test-reports) | Match incoming tester reports to issued UAT and triage findings. |
| [serve-triage](skills/serve-triage) | Open the live triage dashboard. |
| [send-for-review](skills/send-for-review) | Prepare a Teams handoff with preview links, Figma and a screenshot. |
| [commit](skills/commit) | Commit only the changes made in the current task. |
| [get-tasks](skills/get-tasks) | Track weekly asks from Teams or Outlook and match them to Asana work. |
| [create-product-pairings](skills/create-product-pairings) | Generate a product-recommendation import workbook from approved pairing rules. |
| [director-level-edit](skills/director-level-edit) | Edit agendas, updates and messages for senior decision-makers. |

## Install

Run this from the project where you want to use the skills, then pick the skills and agents from the prompt.

```sh
npx skills add lukehaines2/skills
```

Install `create-uat`, `triage-test-reports` and `serve-triage` together, as they share the same records.

## Setup

The skills read settings from the project that uses them. Triage needs a GitHub repository of tester reports, set with `TEST_REPORT_REPO` or the importer’s `--repo` flag. Product pairings need an import template and approved rules. Keep workbooks, credentials and preview links in the projects that own them.

To run the triage tests:

```sh
cd skills/triage-test-reports/scripts && python3 -m unittest test_github_routing
```

## Skills by other people

For interface work I use [Jakub Krehel’s skills](https://github.com/jakubkrehel/skills).
