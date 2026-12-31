# Changelog

All notable changes to this plugin are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions
follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `check.py --fix [NOTE ...]` can be limited to named notes, each a path
  relative to the vault or absolute. Only those notes are written and only
  they get `--fix`'s stderr lines, while the whole vault is still checked,
  a hub still counts its unnamed parts, and a bad path is a usage error
  that exits 2 and writes nothing.

## [0.2.0] - 2026-12-19

### Added

- Kinds that live in a system folder: a kind whose `folder` is one of
  `system_folders`, or starts with one, keeps its notes in that folder at
  the vault root instead of inside an area. `check.py` reports such a note
  as an ERROR when it lies anywhere else and names the folder it belongs in.
  `--fix` does not move it.
- A `contact` kind in `config.example.json`, which lives in `Contacts`.

### Changed

- `new.py` creates a note of such a kind at `<folder>/<name>.md`, or
  `<folder>/<name>/<name>.md` with `hub: true`, and refuses `--area` for it.
  Every other kind still needs `--area`; leaving it out is now a refusal
  with exit 1 that names the areas, no longer a usage error with exit 2.
- A config whose kind `folder` already names a system folder gets these
  rules without an edit: `new.py` no longer creates
  `<area>/<folder>/<name>.md`, notes of the kind inside an area are
  reported, and a folder of that name below an area needs its hub like any
  other. `front_required` of such a kind applies only in its folder at the
  root, not in a folder of the same name inside an area. A config without
  such a kind, whose folders are single names, is checked as before.
- A kind's `folder` may start or end with a slash, which is ignored. One
  with an empty, `.` or `..` component is now a config error.

### Fixed

- `check.py` matches a kind's `folder` of several parts, such as
  `crm/people`, as a whole path. Until now it never matched, so
  `front_required` did nothing there, and a note could get the required keys
  and, with `--fix`, the `progress` of another kind of the same `type`.

## [0.1.0] - 2026-11-26

### Added

- `scripts/config.py`, which reads and validates a vault's `.mimir.json`
  and names the key on any error.
- `scripts/notes.py`, which loads a vault's notes, skipping dot-directories,
  reads their frontmatter (flow and block lists alike) and extracts wikilink
  targets from property values.
- `scripts/check.py`, which checks a vault against its config: states,
  unknown and required keys, `progress` against the counted checkboxes,
  `project` links, folders without their hub, the root, the properties a
  `.base` reads, the size cap and the kinds' templates. `--fix` writes the
  counted `progress`, then rewrites the frontmatter style (see below).
- One frontmatter style: the config keys `key_order`, `list_style` and
  `style_skip_names` and the kind key `front_required`; `check.py` reports
  `list style`, `key order` and `no frontmatter`, and `--fix` rewrites flow
  lists into block lists and reorders the keys, leaving the values and the
  body as they are. A `done` note's `progress` is 100, a `cancelled` note's
  is not checked.
- `notes.front_errors`, and with it a `check` ERROR naming the line, for
  frontmatter a YAML parser would reject: a colon followed by a space, or a
  final colon, inside an unquoted value, an unclosed quote or flow list, text after the closing
  quote or bracket, a tab in the indentation, a reserved first character
  and a stray list item. Obsidian marks such properties as invalid.
- Format rules in `check`, each off until its key is set: `date_keys`
  (unquoted `YYYY-MM-DD` dates), `tag_pattern` (every tag), `warn_words`
  (a WARN on those words in a `description`) and a kind's `name_pattern`
  (its notes' names). One `displayName` per property across all `.base`
  files and `base` code blocks is always checked, except `file.name`, whose
  column may carry a label per base.
- `scripts/split.py`, which splits a long note into a hub and parts, moving
  its text byte for byte and rewriting the links to its sections. Every
  split note lives in its own folder, `<dir>/<name>/<name>.md`, with its
  parts next to it; a note elsewhere is moved there through the app first.
  The hub keeps the leading sections named with `--keep`, for a plan those
  before the first `Phase` or `Task` heading. It refuses an active plan and
  keeps CRLF line endings in the files whose links it rewrites.
- `scripts/new.py`, which starts a note of a configured kind from its
  template in its folder, keeping the template's line endings, and `scripts/scaffold.py`, which creates the
  missing templates.
- `scripts/obsidian_cli.py`, which calls the Obsidian CLI in the vault's
  directory and treats `Error:` on stdout or stderr as a failure at exit 0.
- The `mimir` skill: where a note goes, the four commands, and the red
  lines for moving and splitting.
- `README.md`, a complete `config.example.json`, and evals for filing a
  note, starting a project, splitting a plan and fixing `progress`.
