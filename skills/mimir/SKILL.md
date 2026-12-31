---
name: mimir
description: >-
  Keep an Obsidian vault in shape from the rules in its `.mimir.json`, which
  name the areas, the states, the kinds of note and their folders. Use this
  when a note has to be filed or moved and the question is where it goes,
  when a project, plan or other configured kind of note is started, when a
  long note or a finished plan is split into a hub and parts, when a plan's
  `progress` has to be counted, and whenever `mimir check` or vault-check
  reports a mimir finding. It holds the decision of where a note goes, the
  four commands with their flags, and the red lines for moving and splitting.
allowed-tools:
  - Bash(python3 -B "${CLAUDE_SKILL_DIR}/scripts/check.py":*)
---

# mimir

mimir keeps one vault's structure in line with one file, `.mimir.json` at
the vault root. Read that file before you decide anything: it is the only
source of the vault's areas, states and kinds, and this skill holds none of
them. When it is missing or a command exits 2 naming a key, stop and tell
the user which key to fix in `.mimir.json`.

The vault is the directory that holds `.mimir.json`: `MIMIR_VAULT` when that
is set, else the current directory or the nearest parent that has the file.
Pass it as `--vault` to every command below, because only `check.py` reads
`MIMIR_VAULT` on its own. The commands are `"${CLAUDE_SKILL_DIR}/scripts/"`
followed by the script name, run with `python3 -B`.

## Where a note goes

Decide in this order, reading each value from `.mimir.json`:

1. **Its kind.** A note's kind is the entry in `kinds` whose `type` it
   carries: `note_type` when the kind sets one, else the kind's name. Two
   kinds may share a `type` (a `season` kind can make `type: project`
   notes); then the kind whose `folder` the note lies in wins.
2. **Its area.** One of `areas`, the top-level folders. Ask the user when
   the note fits two. A kind whose `folder` is one of `system_folders`, or
   starts with one, has no area: its notes live in that folder at the vault
   root. Nothing else goes in a `system_folders` entry by hand, and at the
   root only what `root_allowlist` names (patterns such as `*.base`).
3. **Its folder.** Inside the area, or at the root for a kind of a system
   folder:

   | The kind has | The note is |
   | --- | --- |
   | `hub: true`, no `folder` | `<area>/<name>/<name>.md`, a folder with its hub |
   | `hub: true` and a `folder` | `<area>/<folder>/<name>/<name>.md` |
   | `hub: false` and a `folder` | `<area>/<folder>/<name>.md` |
   | `hub: false`, no `folder` | `<area>/<name>.md` |
   | `hub: false` and a `folder` in `system_folders` | `<folder>/<name>.md` |
   | `hub: true` and a `folder` in `system_folders` | `<folder>/<name>/<name>.md` |

   Every folder with notes in it below an area needs its hub, the note of
   the folder's own name, unless the `folder` of a kind that lives in the
   areas names it.
4. **Its project.** A note that belongs to a project carries
   `project`, a one-item list holding a quoted wikilink `"[[Hub]]"` to a
   `type: project` note, and
   stays where its kind puts it.
5. **Its frontmatter.** Its `status` is one of `states`, or one of the extra
   states `states_by_type` lists for its `type`. A note with a `type` uses
   only the keys in `view_properties`, `allowed_keys` and its kind's
   `required`, and every `required` key has a value. When the config sets
   them, each key in `date_keys` holds an unquoted `YYYY-MM-DD` date, each
   tag matches `tag_pattern`, and the note's name matches its kind's
   `name_pattern`. The keys follow `key_order`, every list takes the form
   `list_style` names, and a note in the folder of a kind with
   `front_required` has frontmatter at all.

A note whose `type` no kind names is filed by area alone. Propose the path
and wait for the user before you move a note that already exists.

## The commands

| Command | Does |
| --- | --- |
| `check.py [--vault PATH] [--fix [NOTE ...]] [--report-only]` | checks the vault and prints one `LEVEL rel: message` line per finding |
| `new.py KIND NAME [--area AREA] [--parent NAME] [--vault PATH]` | starts a note of a kind from its template and prints its path; `--area` is required, except for a kind of a system folder, which refuses it |
| `split.py NOTE [--vault PATH] [--level N] [--keep HEADING] [--dry-run] [--force]` | splits a note into a hub and parts in the note's own folder |
| `scaffold.py [--vault PATH] [--dry-run]` | creates the missing templates of the kinds |

### check

`check.py` only reads. It exits 1 on any ERROR, 0 with `--report-only`, and
2 when `.mimir.json` is wrong. `--fix` first writes the counted `progress`
into each note whose kind has `"progress": "checkboxes"`, changing only that
line, then rewrites each frontmatter into the style, then checks. Naming
notes after `--fix`, as paths relative to the vault or absolute, limits the
writes to those notes, because several sessions may work in one vault. The
whole vault is still checked and every finding still prints; only named
notes get the `fixed`, `WARN` and `ERROR` lines on stderr. A named hub still
counts its parts at any depth, but a part is written only when it is named
too, and a named part does not write its hub. A path without `--fix`, one
outside the vault, or one that names no note of the vault is a usage error:
exit 2 with one `mimir: ...` line on stderr, and nothing is written. Progress
is the share of `[x]` and `[-]` boxes among all boxes outside fenced code,
as a whole number; a hub counts its parts too, and the parts of its
parts at any depth, and a part carries no
`progress` of its own. A `done` note has 100 whatever its boxes say, and a
`cancelled` note's `progress` is not checked.

The style rewrite turns flow lists into block lists when `list_style` is
`block` (a quoted item keeps its quotes, a wikilink item gets double
quotes) and puts the keys in `key_order`. No value, comment or line ending
changes, and the body stays byte for byte. A frontmatter it cannot read
safely, such as a nested or multi-line flow list, an anchor, or a comment
between keys it would move, stays as it is and gets
`style: not rewritten` with the reason. `--fix` prints each named path as
it writes it. A note that is a symlink is left as it is, with a WARN. A
write that fails is an ERROR naming the note, and `check.py` then exits 1,
even with `--report-only`. A symlink to a missing file, or a note that
cannot be read, is a WARN and is skipped.

What a finding asks for:

- `status "..." is not allowed`: set a state from `states` or from
  `states_by_type` for the note's type. Ask the user which one is true.
- `unknown key ...`: the key is in no list of the config. Rename it to a
  known one or ask the user whether the config should allow it.
- `... missing, kind ... requires it`: fill the key from the note's text;
  do not invent a value.
- `progress ..., counted ...` or `progress missing`: run `check.py --fix`.
- `list style: ...` or `key order: ...`: run `check.py --fix`. When it
  says `style: not rewritten`, rewrite that frontmatter by hand into the
  form the reason names; change no value.
- `no frontmatter, kind ... requires it`: give the note the kind's `type`
  and its `required` keys, from the note's own text.
- `done, but part ... is ...`: the hub is closed while a part is open.
  Ask the user which of the two is wrong.
- `project [[...]] does not resolve` or `is not a type project note`:
  point `project` at the project's hub.
- `folder without its hub ...`: create the hub with `new.py`, or move the
  notes where their kind puts them.
- `kind ... belongs in .../`: the note lies outside the system folder of its
  kind. Propose the path there, then move it with `obsidian move`; `--fix`
  moves nothing. The parts of a split note move with their hub: only the hub
  is reported, so move each part into the hub's new folder too. When the
  `type` is what is wrong, ask the user for the right one.
- `not allowed at the root` or `folder at the root is no area`: file the
  note or folder where its kind puts it (see "Where a note goes").
- `unknown property ...` in a `.base`: the base reads a property that no
  note may carry. Fix the base, not the notes.
- `... is ..., not an unquoted YYYY-MM-DD date`: write the date as
  `2026-11-26`, without quotes. Ask the user when the day is unclear.
- `tags ... do not match the tag_pattern`: rename the tag to the pattern's
  form, such as `bee-keeping` for `Bee_Keeping`.
- `name does not match ..., the name_pattern of kind ...`: rename the note
  with `obsidian rename` to the pattern's form; propose the name first.
- `property ... has 2 labels`: the bases and `base` code blocks give one
  property different `displayName` values. Pick one with the user and set
  it in every base the finding names. `file.name` is exempt: the name
  column may carry a label per base.
- WARN `description contains ..., from warn_words`: rewrite the
  description in the vault's language for property values.
- WARN `... bytes, over the cap`: split the note, unless it is an active
  plan.
- WARN `template of kind ... is missing` or `has no status`: run
  `scaffold.py`, or add `status:` to the template.

### new

`new.py` makes a kind's note where "Where a note goes" puts it, from the
kind's `template` with `{{title}}` (or `{{name}}`) and `{{date}}` filled,
the placeholders Obsidian's Templates plugin fills too. Give `--area AREA`
for a kind that lives in the areas, and leave it out for a kind of a system
folder. `--parent NAME` sets
`project` to the one-item list `"[[NAME]]"` and needs a template with
frontmatter. It refuses a name that exists anywhere in the vault, a name
with one of `/ \ : # ^ | [ ] * " < > ?`, an unknown kind or area, an area
that is missing or does not belong, and a vault where `obsidian version` fails. It exits 0 and prints the path, 1 on
a refusal, 2 on a config error or when the app has another vault open
(`obsidian vault info=path` must name `--vault`).

A base's New button in the app is the other way in: it fills `type` and
`status` from the view, but Obsidian puts the file wherever its "default
location for new notes" says, often the vault root. Move such a note where
its kind puts it with `obsidian move`, then run `check.py`.

### split

`split.py` cuts a note at one heading depth: the lowest that occurs more
than once outside fenced code, or `--level N`. For a plan with
`## Phase` headings, split at the phase level. Every split note gets its
own folder: a note not yet at `<dir>/<name>/<name>.md` is moved there with
`obsidian move` first, so plain links keep resolving to the hub. The hub
keeps the note's frontmatter, the text above the first section and the
leading sections named with `--keep HEADING` (repeatable), then a
`## Parts` list. For a plan, the default is to keep every section before
the first `Phase` or `Task` heading, such as `## Global Constraints`. Each
part is one section, named `<note> – <heading>` with the en dash kept, and
sits next to the hub. Links into a moved section are rewritten to its part:
`[[Note#Heading]]` (heading matched regardless of case, as Obsidian does),
`[[Note#^block]]`, the same as embeds, and Markdown links
`(Note.md#Heading)`. Every link into the note that stays as it is gets a
line, `would leave FILE: LINK (reason)` in a dry run and `left FILE: LINK
(reason)` in a real run; read them, since a plain `[[Note]]` now opens the
hub.

Always run `--dry-run` first and show the user its output. `split.py`
refuses a note under the size cap unless `--force` is given, a note the
config skips (`size_skip_folders`, `size_skip_types`, `size_skip_names`), a
plan with `status: active`, a part name that exists anywhere, a note that
is a symlink, and a vault where the Obsidian app does not answer (exit 1)
or has another vault open (exit 2). It re-reads the note after the move
and before the hub write and stops, naming the note, if it changed; a
failed write lists the parts created before it. A split of a plan writes each
part's frontmatter itself (`type: plan-part` and the hub's `status`, no
`progress`); do not add it. Then run `check.py --fix` for the hub's `progress`.

### scaffold

`scaffold.py` writes a template for each kind whose `template` file is
missing: frontmatter with the kind's `type`, `status: planned` when the kind
has `has_status`, and its `required` keys empty. It never touches a file
that exists. Run `--dry-run` first.

## Red lines

- **Notes move only through the Obsidian CLI**, with the app running:
  `obsidian move path=<old> to=<new>`, `obsidian rename path=...`,
  `obsidian delete path=...`, each with `< /dev/null`. Never `mv`, `rm` or a
  rename in the shell, because only Obsidian rewrites the links. An `Error:`
  on stdout or stderr is a failure even at exit 0: stop there.
- **Never split an active plan.** A plan over the cap is split right after
  it is written or once it is closed, never while it runs.
- **Text moves, it is never rewritten.** A split or a move keeps every
  sentence. Joining the parts gives the original note back; do not reword,
  shorten or merge text on the way.
- **`check` reads, `--fix` writes only `progress` and the frontmatter
  style.** Every other finding is fixed by hand, one batch at a time, after the user agrees.
