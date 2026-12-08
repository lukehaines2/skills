# Optimisation Skills

Luke Haines’s growing collection of agent skills for writing, day-to-day work and ecommerce optimisation.

| Collection | Skills |
| --- | --- |
| [General](skills/general) | ELI5, director-level editing, three-sentence emails, three reply lengths, restating a brief and making a scoped Git commit |
| [Optimisation](skills/optimisation) | Experiment builds, UAT workbooks, Applause triage, task intake, review handoffs, naming, Hybris, competitor monitoring and Figma design guides |
| [Interface](skills/interface) | Jakub Krehel’s interface review chain and related UI, accessibility, layout, colour, typography and writing skills |

## Install

Run the installer from the project where you want to use the skills. Select the skills and agents you want from the prompt.

```sh
npx skills add lukehaines2/optimisation-skills
```

For a few general skills across Codex projects, use a global install.

```sh
npx skills add lukehaines2/optimisation-skills --skill eli5 director-level-edit reply-short -a codex -g
```

For work on an experiment, install the skills that belong together in that project. Install `create-uat`, `triage-applause` and `serve-triage` together for the UAT-to-triage flow. Install `get-tasks` with `gh-rename` for Asana-matched task intake. Install the interface collection together when you want cross-discipline reviews.

## Work setup

The work skills use project-supplied settings and approved integrations. Give Applause triage the report repository via `APPLAUSE_REPORT_REPO` or the importer’s `--repo` flag. Hybris needs a native workbook template and the approved pairing rules. The monitor and Figma skills are entry points into a configured project with its own runbook or design guide. Keep workbooks, credentials, preview links and live run state in the projects that own them.

## Upstream skills

The interface collection is a snapshot of the locally used [Jakub Krehel skills](https://github.com/jakubkrehel/skills), distributed under the accompanying MIT license. The [prototype](https://github.com/mattpocock/skills/tree/main/skills/prototype) and [video-explainer](https://github.com/petergyang/video-explainer) skills are available from their original authors.
