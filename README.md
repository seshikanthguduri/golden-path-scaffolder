# Golden-path scaffolder: a working stack on day one

A from-scratch reference implementation of the pattern, built for learning and
demonstration. It recreates, in generic form, the "developer portal vending
machine" pattern; it contains no employer's configuration, counts, or code.

Assisted-by: Muse

## The problem

Every new service used to start the same way: days of tickets and trial and
error before any real work. Create a repo — with what layout? Set permissions
— whose, exactly? Wire CI — which steps? Provision cloud infrastructure —
into which account, with what guardrails? Teams without prior experience of
the toolchain burned their first attempts just standing still, and every
hand-assembled repo drifted into a slightly different shape.

## The pattern

Encode the answers once, as a **golden path**, and let a developer portal
hand them out self-service:

1. **The team picks a flavor.** One request: service name, owning team.
2. **The portal triggers; the pipeline provisions.** The portal itself is
   not the executor — it records the request and kicks off the machinery
   that does the work and reports back. (This demo is that machinery's
   core: the generator.)
3. **Out comes a complete, ready repo:**
   * a Gradle/Java skeleton that builds with the wrapper,
   * `CODEOWNERS` and a `permissions.yaml` RBAC-style manifest — access is
     declared in the repo and changed by pull request, not console clicks,
   * a CI workflow that builds and tests on every push,
   * a Terraform module for the AWS account baseline, with the provider
     pinned by `allowed_account_ids` to the team's own account, so the
     golden path cannot accidentally provision anywhere else.
4. **Result:** a team with no prior knowledge of the tools has a working
   stack the same day and spends its time on the actual problem.

## Architecture

```
 team ──► ┌───────────────┐  request   ┌──────────────────┐
          │    PORTAL     │ ─────────► │  PIPELINE /      │
          │ catalog, form,│            │  SCAFFOLDER      │
          │ tracks status │ ◄───────── │  (this project)  │
          └───────────────┘  report    └────────┬─────────┘
                                                │ generates
                                                ▼
                        ┌──────────────────────────────────────┐
                        │  service repo                        │
                        │  ├─ Gradle skeleton + wrapper layout │
                        │  ├─ CODEOWNERS + permissions.yaml    │
                        │  ├─ .github/workflows/ci.yml         │
                        │  └─ terraform/ ──► AWS account       │
                        │       baseline (account-pinned)      │
                        └──────────────────────────────────────┘
```

* `src/scaffolder/generate.py` — the template set and generator. Templates
  are plain strings: a golden path's value is the decisions it encodes.
* `src/scaffolder/cli.py` — `new` command with a `--dry-run` preview mode,
  the same preview a portal shows before provisioning.

## Run it

```console
$ python3.12 -m venv .venv && .venv/bin/pip install pytest
$ .venv/bin/python -m pytest

$ PYTHONPATH=src python3.12 -m scaffolder new payments-api \
      --team payments --out ./repos
$ PYTHONPATH=src python3.12 -m scaffolder new payments-api \
      --team payments --out ./repos --dry-run   # preview only
```

Generated Gradle projects build with `./gradlew build` after a one-time
`gradle wrapper` (the wrapper jar is a binary and is generated, not checked
in — the layout and `gradle-wrapper.properties` are included). The Terraform
module is files-only in this demo: run `terraform init && terraform validate`
where Terraform is available.

## Alternatives, and how to choose

| Approach | What it is | Choose it when |
|---|---|---|
| **This pattern** (portal + scaffolder + account-pinned IaC) | The *architecture*: self-service request in front, auditable generation behind | You are designing the program, whatever tools you plug in |
| Backstage Software Templates | Open-source portal + scaffolder, huge plugin ecosystem | You want to own and extend the portal itself, and can staff it |
| Port (commercial portal) | Managed developer portal with catalog, self-service actions, scorecards | You want the portal as a product, not a project — buying beats building when platform headcount is scarce |
| Copier / Cookiecutter | Standalone project templating, no portal | The generation is all you need; requests can arrive by ticket or CLI while you validate the template's value |
| Hand-rolled scripts / wikis | Documentation and shell scripts | Only as a stopgap — unenforced, drifts immediately, and is exactly the problem the golden path exists to kill |

How to choose, in order: (1) fix the template's contents first — the
decisions (layout, ownership, CI, account guardrails) are the product;
(2) generate with the simplest engine that expresses them; (3) add the
portal when request volume and discoverability justify it, keeping the
portal as a trigger and tracker, never the executor.

## License

MIT — see `LICENSE`.
