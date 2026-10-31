# Applying this to NurseSync-repo

I inspected the live repository before writing these files. Four things in it
conflict with a documentation site, and the steps below fix each one.

## What I found

| Finding | Why it matters |
|---|---|
| `mkdocs.yml` is **0 bytes** (empty) | There is no site configuration at all — nothing would build |
| `.github/workflows/deploy-demo.yml` publishes the demo to Pages via `upload-pages-artifact` | GitHub Pages accepts **one** source. A second MkDocs workflow would fight this one for the `pages` concurrency group |
| Journals sit flat: `journals/journal.md`, `journals/journal-ishaan.md` | Course structure expects `journals/<roll>-<name>/journal.md`. **Pushp's journal is missing entirely** |
| `.DS_Store` is committed, no `.gitignore` exists | macOS clutter in the repo, and `site/` + `.venv/` will follow |

Also worth deciding: `proposal/` holds the real PDF and LaTeX source, while
`project-proposal/` is empty apart from a `.gitkeep`. Two folders for one thing.

---

## Step 1 — Copy the files in

From this package, copy into the root of `NurseSync-repo`:

```
mkdocs.yml                        overwrites the empty file
README.md                         replaces the 3-line stub
Makefile                          overwrites
requirements-docs.txt             new
.gitignore                        new
docs/                             new (site source)
journals/                         new structure - see Step 2 first
.github/workflows/deploy-pages.yml  new
```

## Step 2 — Restructure the journals

```bash
cd ~/Desktop/NurseSync-repo

mkdir -p journals/1024030732-shivansh journals/1024030950-ishaan journals/1024030941-pushp

git mv journals/journal.md        journals/1024030732-shivansh/journal.md
git mv journals/journal-ishaan.md journals/1024030950-ishaan/journal.md
```

Then copy `journals/1024030941-pushp/journal.md` from this package — that one
does not exist in the repo yet.

## Step 3 — Remove the old workflow

The new `deploy-pages.yml` publishes **both** the docs site and the demo, so the
old one has to go or the two will overwrite each other's deployments:

```bash
git rm .github/workflows/deploy-demo.yml
```

After this, the site is at `/` and the demo moves to `/demo/`.

## Step 4 — Stop tracking .DS_Store

```bash
git rm --cached .DS_Store
find . -name '.DS_Store' -delete
```

## Step 5 — Commit and push

```bash
git add -A
git commit -m "docs: add MkDocs Material site, restructure journals, unify Pages deployment"
git push
```

Check the **Actions** tab for a green run. Pages source should already be set to
**GitHub Actions** (your existing workflow used it), so nothing to change there.

Your site will be live at **https://shivansh26sharma.github.io/NurseSync/**

---

## Before you publish — fill these in

1. **`docs/index.md`** — the *Academic Supervisor* line is a placeholder.
2. **Decide on `proposal/` vs `project-proposal/`.** If the course requires the
   `project-proposal/` name, `git mv proposal/* project-proposal/` and update the
   two links in the deliverables table of `docs/index.md`. If not, delete the
   empty `project-proposal/`.
3. **Team emails** — add a column to the profile table in `docs/index.md` if required.

## Run it locally first

```bash
pip install -r requirements-docs.txt
make serve      # http://127.0.0.1:8001
```

Port 8001 deliberately — 8000 is the transcription server.
