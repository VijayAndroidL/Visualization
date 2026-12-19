# Project context

Status as of 2026-12-19: new project, no application code yet.

This document was written from the local repository and setup session only. The
contents of the related Claude Project on claude.ai were not available and are
not reflected here.

## Goals

- Validate a web-based application (from the README).
- The repository name suggests an automotive, virtual-loop testing context. The
  exact meaning is not confirmed; see the open questions.

## Requirements

None have been confirmed yet.

## Decisions made so far

- This repository is the workspace for the project.
- `main` is the default branch. Imported project work goes on `project-import`.
- Passwords and tokens are not committed.

## Proposed, not decided

- Python with pytest and Playwright for browser tests. The existing
  `.gitignore` is a Python template, but no language has been confirmed.

## Open questions

1. Which web application is being validated, and where does it run?
2. What does "Virtual Loop" mean here: software-in-the-loop testing with
   simulated vehicle signals, repeated automated browser tests, or something
   else?
3. Which language and test tools should be used?

## Open tasks

- [ ] Bring in the code, requirements and decisions from the Claude Project.
- [ ] Answer the open questions and record the requirements here.
- [ ] Choose the tools and create the initial project structure.
- [ ] Add the first automated test.
