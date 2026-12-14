# Project SDLC baseline

Workflow-Version: 1.1

Use this workflow before implementing a new software project. For an existing project, read its current architecture, commands and conventions first. Reuse equivalent artifacts; an ordinary fix needs a short change plan and evidence, not a new project scaffold. Follow the user's scope and existing authorization. Do not interpret this document as approval to deploy, publish, spend money or contact others.

## Start

1. Inspect the target directory and its instructions. Identify the actual project root; preserve existing work.
2. For a new project, run the bundled bootstrap script against that root. The script creates portable `.sdlc/` documents and agent entry points. It does not choose a stack, install dependencies, initialize Git, commit or deploy.
3. Fill intent, specification and plan from the request before application code. State assumptions. Ask only about missing information that materially changes scope or risk; otherwise continue with sensible choices. Authorization already provided by the user carries forward: no repeated approval between routine local stages.

## Framework scaffolding

Planning artifacts belong in the real project root before feature implementation.
Some framework generators, including create-next-app, require an empty target and
reject that root after SDLC bootstrap. In that case:

1. Keep completed SDLC artifacts in the real root. Create a separate empty temporary
   directory with the intended project basename (so generated package names are
   correct). Run the chosen framework generator there.
2. Inspect the generated files and generator status. Compare destination paths
   before copying. Transfer framework source/configuration into the real root;
   preserve existing SDLC documents and agent instructions. Merge overlapping
   instruction files deliberately. Resolve other conflicting content before copying
   instead of forcing an overwrite.
3. Exclude the temporary `.git`, `node_modules` and build caches. Install and verify
   dependencies in the real root using the framework's package manager and lockfile.
   Inspect Git status if already versioned; initialize Git for a new project when
   in scope. Verify the starter build before feature work.

Do not delete planning artifacts to make a generator accept the directory. A
framework skeleton is setup, not completion of the application. If no generator is
needed, implement directly in the planned project. Bootstrap reports a checksum
warning when an existing project workflow differs; review the difference and
preserve project-specific policy rather than silently replacing it.

## Stages and exit evidence

| Stage | Artifact | Ready to advance when |
| --- | --- | --- |
| Plan | `.sdlc/intent.md` | Problem, users, outcomes, scope, exclusions and observable acceptance criteria are explicit. Unknowns affecting correctness are resolved or identified as blockers. |
| Design | `.sdlc/spec.md` | Core flows, data/identity, interfaces, permissions, failure behavior and relevant UI constraints support the acceptance criteria. Material tradeoffs and migration risks are recorded. |
| Build | `.sdlc/plan.md` plus implementation | Work is split into reviewable changes, each with verification. Reuse the project's stack and patterns. Update the plan when scope changes. |
| Test | `.sdlc/verification.md` | Relevant tests, type/static checks, build and applicable UI checks have fresh results. Mark unavailable checks as gaps, not passes. Add regression coverage for meaningful bug fixes. |
| Deploy | `.sdlc/release.md` | Target, authorized scope, exact source/image identity, validation, migration, backup and recovery are recorded. Production mutation follows the user's authorization and actual environment permissions. |
| Maintain | `.sdlc/operations.md` | Ownership, health/error signals, backup/restore and incident response are defined for the project's operating model. Incidents produce a regression and a tracked change proposal. |

The file names are defaults. Link existing equivalent documents instead of duplicating them. For a small project, keep each artifact brief. A local utility does not need a production pipeline or on-call setup; record why a stage is not applicable. Empty templates are not completed stages.

## Verification and review

- Derive checks from acceptance criteria and failure modes. Before fixing a reproduced bug, run the failing case when practical. Preserve test intent; explain expectation changes caused by new requirements.
- Verify UI behavior in a browser when interaction matters; HTML rendering alone does not prove clicks, focus, async suggestions or navigation work.
- Separate implementation from review. Use a fresh reviewer/context for material permission, pricing, data migration or release changes when available. Otherwise disclose self-review and use deterministic checks; do not pretend a second reviewer ran.
- Audit auth and data exposure boundaries. Use per-account secrets or activation flows, protect production credentials, and avoid public/default passwords in generated scaffolds.
- Set up stack-appropriate CI once a runnable build exists: relevant checks must fail visibly. Keep deployment permissions separate from ordinary coding permissions. Instruction files guide agents; they do not replace CI, branch protection or access controls.

## Version and release

Keep artifacts and code together in version control. Before releasing, identify the exact commit and immutable build output. If the user explicitly requires an uncommitted release, record the exception, archive checksum and complete source inventory. Do not stage unrelated work or invent approval records.

For stateful changes, verify migration on isolated representative data, create a consistent backup, and distinguish application rollback from data restore. A backup file or old image alone is not evidence that recovery works. Use scoped credentials and preserve the target's configuration.

## Feedback and proportionality

Start with deterministic health/error/backup checks appropriate to traffic and risk. Add agent diagnosis with read-only access first; route fixes through the normal verification/release path. Scheduling monitors, notifications or autonomous production actions requires the user's requested scope.

Record actual verification commands, results and limitations at handoff. Improve this workflow from recurring failures, with a small evaluation set when agent instructions change materially. Do not add process artifacts or parallel agents merely to satisfy a template.

Reference: https://claude.com/resources/articles/the-ai-native-sdlc-playbook . This is a tool-neutral local adaptation, not an official standard or certification.
