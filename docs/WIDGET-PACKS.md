# Widget packs: open widgets for everyone (v2.24)

A widget pack adds a data source, a ready-made widget, or both, to OmarchyTV. Anyone can write one, in any language,
and share it as a folder or a git repository. Once a pack is installed, the AI maker can use it by name ("make me a
widget with the Juventus pack"), and you can place its ready-made widget without any AI.

```sh
omarchy-link widgets install https://github.com/you/omarchytv-juventus   # or a local folder
omarchy-link widgets list
omarchy-link widgets add juventus          # put the pack's ready-made widget on the TV
omarchy-link widgets remove juventus
omarchy-link widgets export ai-rome rome.json && omarchy-link widgets import rome.json
```

Installing asks for confirmation, because **a pack's source is a program that runs on your PC**, as you, every few
minutes. Read it first, as you would any Omarchy plugin. The AI can only use packs you installed; it never writes or
installs code. The TV never runs pack code: it gets plain text.

## The folder

```
~/.config/omarchy-link/widget-packs/<name>/
├── manifest.json
├── source        optional, executable
└── widget.json   optional, a ready-made recipe
```

### manifest.json

```json
{
  "name": "github-repo",
  "description": "A GitHub repository: stars, open issues, latest release.",
  "version": "1.0.0",
  "author": "You",
  "homepage": "https://github.com/you/omarchytv-github-repo",
  "fields": {"stars": "stars", "issues": "open issues", "release": "latest release tag"},
  "args": {"repo": "owner/repo, e.g. basecamp/omarchy"},
  "refreshMin": 60
}
```

`name` must match the folder: lowercase letters, digits and `-`, up to 40 characters. The AI sees `description`,
`fields` and `args`, so write them clearly.

### source

Any executable: Python, shell, Go, Node… OmarchyTV runs it without a shell, in the pack's folder:

- **stdin**: `{"args": {...}, "lang": "it"}`, the args from the recipe, and the person's language.
- **stdout**: one JSON object of fields, for example `{"stars": 12345, "issues": 87, "release": "v3.2.0"}`. Field
  names are `[a-z][a-z0-9_]{0,23}`; values are strings or numbers (lists and objects are passed as JSON text, which
  is what a `chart` view reads). At most 64 KB.
- **within 20 s**; a non-zero exit or bad JSON shows "no data" on the widget, and the other sources go on.
- **Environment**: `PATH`, `HOME`, the `XDG_*` folders, `LANG`, `TZ`, `OMARCHY_WIDGET_LANG`, and
  `OMARCHY_OFFLINE=1` when the person turned on offline mode. Respect it: answer from a cache, or with "offline".
- Keep secrets (API keys) in your pack's own config under `~/.config`, never in `widget.json`.

### widget.json (a recipe)

The same format the AI writes:

```json
{
  "title": "Omarchy on GitHub", "icon": "★", "size": [3, 2], "refreshMin": 60,
  "sources": {"gh": {"type": "pack", "name": "github-repo", "args": {"repo": "basecamp/omarchy"}}},
  "view": {"type": "lines", "rows": [{"label": "Stars", "value": "{gh.stars}"},
                                     {"label": "Release", "value": "{gh.release}"}]}
}
```

- `size`: cells of the TV's 12 × 6 grid. `refreshMin`: 5 to 1440.
- `sources` (up to 6): `pack` `{name, args}`, `weather` `{place}` or `{lat, lon}`, `json` `{url, pick: {field:
  "a.b[0].c"}}`, `rss` `{url, items}`, `time` `{tz}`, `countdown` `{date}`, `pc`, `text` `{text}`. `json` and `rss`
  need `https://` (or `http://` to your LAN), and each new host is approved on the TV once.
- `view`: `lines` (up to 8 `{label, value}`), `stat` `{value, unit, label, delta}`, `text` `{text}` (up to 30 lines),
  or `chart` `{source, field, kind: spark | bars}` where the field is a JSON list of numbers.
- Templates use `{source.field}`; a missing value shows as `–`.

A complete example is in `pc-plugin/omarchy-link/examples/widget-packs/github-repo` (in the plugin repository:
`examples/widget-packs/github-repo`). Share yours: open an issue or a pull request with a link, and we will list it.
