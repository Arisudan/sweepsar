# Contributing to sweepsar

Thanks for helping. sweepsar is a small, dependency-free planner, and contributions of all sizes
are welcome: bug reports, docs, tests, features.

If you find sweepsar useful, a star on the repository helps others find it. It is entirely optional
and never a condition for contributing.

## Ground rules

- **Safety first.** sweepsar only plans. Changes must never add code that connects to, arms,
  configures or controls a vehicle.
- Keep the runtime **dependency-free** (standard library only).
- Open an issue before starting anything large, so we can agree on the approach.
- Be kind. See the [Code of Conduct](CODE_OF_CONDUCT.md).

## Finding something to work on

- [Good first issues](https://github.com/Arisudan/sweepsar/labels/good%20first%20issue): small, well-scoped, with pointers to the files involved.
- [Help wanted](https://github.com/Arisudan/sweepsar/labels/help%20wanted): larger pieces where we would love a hand.
- [Discussions](https://github.com/Arisudan/sweepsar/discussions): questions, ideas, and sharing how you use SweepSAR.

Comment on an issue before starting so two people do not do the same work.

## Your first pull request

A checklist for newcomers. Every step is small, and we are glad to help with any of them.

1. **Pick an issue** from [good first issues](https://github.com/Arisudan/sweepsar/labels/good%20first%20issue) and comment, for example: "I'd like to take this." Wait for a maintainer to assign it to you.
2. **Fork** the repository and clone your fork.
3. **Create a branch**: `git checkout -b feat/short-description`.
4. **Set up**: `pip install -e ".[dev]"` (see below).
5. **Make the change** and add a test for it.
6. **Run the checks**: `ruff check . && mypy sweepsar && xvfb-run -a pytest -q`.
7. **Commit** with a [Conventional Commit](https://www.conventionalcommits.org/) message, for example `feat: add --version flag`.
8. **Push** to your fork and open a pull request. Fill in the template and write `Closes #<issue number>`.
9. **Respond to review.** Review is a normal part of the process, not a judgement. Push follow-up commits to the same branch.

Stuck at any step? Ask in the issue or in [Discussions](https://github.com/Arisudan/sweepsar/discussions).

## Development setup

```bash
git clone https://github.com/Arisudan/sweepsar.git
cd sweepsar
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check . && xvfb-run -a pytest -q   # xvfb is only needed for the desktop-app tests
```

Python 3.9 or newer is supported, so avoid syntax newer than 3.9 at runtime.

## Optional: pre-commit

After installing the development dependencies, run `pre-commit install` to run Ruff and
whitespace checks automatically before each commit. To run the hooks across the whole
repository, use `pre-commit run --all-files`.

## Making a change

1. Branch from `main`: `git checkout -b feat/short-description`.
2. Add or update tests. Every behaviour change needs a test.
3. Run `ruff check .`, `mypy sweepsar`, and `pytest -q`. CI runs the same checks.
4. Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`,
   `test:`, `chore:`, `refactor:`.
5. Open a pull request and fill in the template. Keep it small and focused.

## Using AI tools

AI-assisted contributions are fine if you have read, run and understand every line, and you say
so in the pull request. You are responsible for what you submit.

## Reporting bugs

Use the bug-report issue form. Please include the command you ran, your input file (or a small
sample), and the output. For security problems, follow [SECURITY.md](SECURITY.md) instead.

## For maintainers: replying to newcomers

Short, warm and specific replies keep contributors coming back. Adapt these templates.

**Someone asks to take an issue**

> Thanks for picking this up, @name! I've assigned it to you. The files to look at are listed in the issue, and `CONTRIBUTING.md` has the setup steps. Ask here if anything is unclear. If you can't get to it, just say so and we'll free it up, no problem.

**First pull request opened**

> Welcome, and thank you for your first contribution to SweepSAR, @name! CI will run in a moment. I'll review it within a couple of days. If a check fails, the log usually explains why. Feel free to ask if it doesn't.

**Review with requested changes**

> Thanks, this is close. A few small things before we merge: (1) ... (2) ... Push to the same branch and the PR updates automatically. Nice work so far.

**A claimed issue goes quiet (after about two weeks)**

> Hi @name, are you still working on this? No pressure at all. If you're busy, I'll unassign it so someone else can pick it up, and you're welcome back any time.

**Merged**

> Merged. Thank you, @name! Your change will be in the next release. If you'd like another issue, `help wanted` has bigger ones.

**Declining a change**

> Thank you for the effort and for opening this. We can't merge it because <reason>. Here is what would change that: <suggestion>. I'm happy to talk it through in the issue.

Always be kind, thank people for their time, and follow the [Code of Conduct](CODE_OF_CONDUCT.md).
