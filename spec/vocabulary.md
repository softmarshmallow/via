# Vocabulary (v1)

Every word a user writes, on one page, with the chapter that defines it (`spec/<chapter>.md`). A
key means one thing in every table it appears in (principle 9); where it appears in several, it has
one row and the others point to it. A chapter may not use a key, table or selector this page does
not list; a new one is added here first. Exempt: formula function names (listed in `formulas`),
diagnostic codes (listed in `diagnostics`), and anything inside `params` (handed on unread).
Authority: `docs/doctrine.md` (principles 1-13, rulings R1-R33, section 6 applied as recommended on
2026-11-13).

Every example is flat TOML keyed by id (R1): `[feature.mill]`, never `[[feature]]`. A list whose
items a change would name is a table of tables with ids (`[kind.lane.effect.bed]`). A list of plain
values (`assets`, `path`) is a value, replaced whole. Which tables merge and which are replaced:
`documents.md` 6.2 (section 2.5). One exception to R1: a pack's taxonomy entries are keyed by path
(`[taxon."<path>"]`, `assets.md` 5).

Keys use British spelling, as prose does (`colour`, `base_centre`; `assets.md` 1.1).

"(open)" marks what is undecided, with what decides it.

## 1. The eleven nouns

| Noun | v1 meaning | Chapter |
|---|---|---|
| frame | Where coordinates are measured from. The world has one; an import, an instance or a set may have its own. | geometry |
| field | A value at every point, read by the core through its `role`. | fields |
| feature | A point, a path or a region with an id, a kind and attributes. | geometry |
| kind | What a feature does to fields, written as data in a library. | authority |
| authority | How firmly a statement holds: `derived`, `shaped`, `anchored`. | authority |
| asset | An id a pack binds to a shape and its facts. | assets |
| instance | One asset, or one set, in one place. | rules |
| rule | Anything that lowers to plain instances or features: `set`, `run`, `scatter`. | rules |
| layer | One document of a world, with an owner. It refers downward only. | documents |
| change | A named difference over a world, written inline or in a file. Hand edits are changes too. | documents |
| step | The project's own code, run at a declared point (`when`), with declared inputs. | protocol |

Build order in one line: fields from their bases, then features by authority, then rules, then
checks.

Two words for what makes things:

| Word | Meaning | Chapter |
|---|---|---|
| producer | A `run`, a `scatter` or a step: something that makes instances the author did not write one by one. A set is not a producer: its items take the class of what places it, so `by` never names a set (`identity.not_a_producer`). | rules |
| maker | Anything whose output is named `<maker>#<place key>`: a producer, a network (`[network]`), a cells table (`[cells]`), or a feature written with `where`. | identity |

## 2. Rules for every document

### 2.1 Ids and place names (`identity`)

- An id matches `[a-z][a-z0-9_]*`, at most 48 bytes. Lowercase only, so two ids never collide as
  build file names on a case-insensitive file system (R20). An id holds no `.`, `:`, `#`, `@` or
  `/`.
- One namespace per world holds every field, feature, instance, set, run, scatter, network, cells
  table, pin, clear, import, step and layer. Two of them with one id is an error that names both. Kinds (in libraries)
  and changes each have their own namespace. A pack's asset ids are the pack's own namespace
  (`assets.md` 2.1). A `let` name that equals a field name is an error.
- Reserved ids: `world` (the world file's own layer). Reserved place names: `start` and `end` (the
  ends of a path) and `ground` (an instance's footprint feature, `rules.md` 2.1). No mount, kind
  surface or set item may use them (`identity.reserved`).
- A place name is ids joined by dots, resolved left to right. The first part is an id in this world.
  After an import, the rest resolves inside the imported world. After a path, `start` or `end`.
  After an instance, `ground`, a mount of its asset or an item of its set. After a feature, a mount
  or a surface of its kind (one namespace, `surfaces.md` 1). One namespace means no part is
  ambiguous. A part that names nothing is an error that names the nearest match.
- Selector prefixes (`kind:`, `role:`, `tag:`) cannot collide with an id, since ids hold no `:`.
- Produced names (`<maker>#<place key>`) are never written in text (R3, `identity.md` 3). A value
  holding `#` in a key that takes a name is `identity.key_in_text`.

### 2.2 Order (`documents`, `numbers`)

The order of tables and keys in a file never changes a result. Every tie that no key settles breaks
by id, compared bytewise as UTF-8 (principle 7, R19's ordered maps). Conformance holds one case for
it: the same world with its tables shuffled builds to the same digest.

### 2.3 Closed keys (`documents`)

Top-level tables, and the keys of every table except a feature and `params`, come from the closed
lists on this page. An unknown one is `doc.unknown_key` with the nearest listed word as its hint
(`documents.md` 7).

A feature's keys are the reserved keys below plus the attributes its kind declares (in `defaults` or
`requires`). An undeclared key is an error that names the nearest reserved key or declared
attribute. A kind that declares an attribute named as a reserved key is an error.

Reserved on a feature: `kind`, `authority`, `at`, `on`, `path`, `region`, `where`, `follows`,
`smooth`, `starts_at`, `ends_at`, `holds`, `route`, `face`, `remove`, `unset`.

### 2.4 Values (`numbers`, `formulas`)

The **Takes** column says what a key accepts:

| Type | Accepts |
|---|---|
| `length` | A plan coordinate or plan distance in metres, at most three decimals, held as integer millimetres on the lattice (`numbers.md` 3.1). |
| `point` | `[x, y]`, two lengths. With a height, `[x, y, z]`: two lengths and a number, where a row says so (`at`). |
| `number` | A finite double (`numbers.md` 3.3). |
| `integer` | A TOML integer. |
| `bool` | `true` or `false`. |
| `string` | Free text, or a word from a list the row gives. |
| `name` | An id or a place name (2.1). |
| `formula` | A formula string or a number (below). |

Lists and tables of these are written as such ("4 lengths", "list of points").

Words of `numbers.md`: the **lattice** (the integer-millimetre points, 3.1), a **post** (a sample
point of a field's grid, 4), a **window** (a rectangle of posts a field is evaluated over, 6) and a
**halo** (the posts around a window an operation reads, 6).

- Numbers are finite. TOML's `inf` and `nan` are rejected with a code (R26).
- A length is metres with at most three decimals. More is an error, never rounded (R24: integer
  millimetres in the core). Heights are not lengths: they are field values (`numbers.md` 3.1), and
  the third number of `at` is a number.
- A formula is a string in our closed expression language (R6), always marked by a leading `=`:
  `base = "= 20 + 0.06 * y"`. A number is a constant formula. A key that takes a formula takes no
  other string; an unmarked string there is `formula.unmarked`. A parser knows a formula by its key;
  in a feature attribute, which has no Takes, the mark decides (`formulas.md` 1, `documents.md` 7.1).
  Inside a formula, `t` is the fraction along a path and `d`, `sd` the distance and signed distance
  from a feature; `sd` is positive left of a path's travel and inside a region (`numbers.md` 5.5). Formulas read fields and `let` names by name, never by role. The function list has
  no `where` (it is a feature key). A function may read around a point only with a declared halo and
  cap (R28, `formulas.md` 8.6); an open-ended neighbourhood or an algorithm is a step.

### 2.5 Merging (`documents`)

The world file and its layers form **the base**; requested changes merge onto it before the graph
is built (`documents.md` 5, 6).

- **Layers do not merge.** Every entity is declared in one document, and no document writes onto an
  entity declared in another. An id declared in two documents, even if one only adds keys, is
  `identity.duplicate_id`; the hint says to edit it where it is declared, or to write a change
  (`documents.md` 5). A difference over a lower layer's text is a change.
- **Includes do not merge either.** A library adds kinds to the world's one kind namespace; two
  libraries that declare one kind are `identity.duplicate_id`. A world writes onto an included kind
  only through a change (`documents.md` 4).
- Which tables a change merges key by key and which it replaces whole is `documents.md` 6.2's one
  list. `on`, `follows`, `clump`, a feature's `route` and every list item are values, replaced
  whole. Every other table merges to any depth, however it was written.
- `remove = true` deletes an entity or the sub-table it is written in, with no other key beside it.
  `unset = ["key", ...]` deletes keys from the table it is written in. Neither acts on a whole world
  or a top table (`doc.remove_above_entity`); one that names nothing in the base is
  `doc.remove_missing` (`documents.md` 6.1).
- The placement keys `at`, `on`, `path`, `region`, `where` and `follows` exclude each other. Writing
  one in a change deletes the others in that table; writing one other than `path` also deletes
  `starts_at`, `ends_at`, `smooth` and `route`, and one other than `where` deletes `holds`
  (`documents.md` 6.1).
- Changes commute: they apply all at once to the base. Two requested changes whose write sets share
  a key path, or where one path is a prefix of the other, are `doc.change_conflict` naming both, even
  when the values are equal (`documents.md` 6.3).
- What a change body may hold (`documents.md` 6.1):

| In a change body | Result |
|---|---|
| a key on an existing entity; a new entity; `remove`; `unset` | Allowed. |
| top-level `pack`, `seed`, `extent`, `resolution` | Allowed. `pack` swaps the whole pack (the ford pack-swap case). |
| `include`, `name` | `doc.change_fixed`: the include list is settled before any change applies. |
| `[layer.*]` | `doc.not_yet` (M4): adding, removing or re-ranking a layer by change waits for a first pass that settles the layer set. |
| a new kind | `doc.kind_outside_library`. Writing onto or removing an existing kind is allowed. |
| `[asset.*]`, `[material.*]`, `root` | `doc.unknown_key`, hint `pack`: a change reaches a pack only by swapping it. |
| `[change.*]` | `doc.change_nested`. |

- An unknown change name is `doc.unknown_change` with the nearest name. A reference left dangling by
  `remove` is an error that names the table holding it.

## 3. Keys and tables

### Document (`documents`, `numbers`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `name` | string | The world's name; names its build. | documents |
| `extent` | 4 lengths | `[x0, y0, x1, y1]`, a rectangle in the world frame, `x1 > x0` and `y1 > y0`: the world's on the document, the raster's on a field (Fields). | numbers |
| `resolution` | length | Spacing of field samples. Greater than 0. | numbers |
| `seed` | integer (world), string (rule) | What randomness is drawn from. On the world: an integer `0` to `2^63 - 1`, default `0`, used as an unsigned 64-bit value and mixed into every rule's stream; changing it re-rolls everything derived. On a scatter: a name in the id grammar, default the scatter's id; write one only to change it. A run or a set takes none: `seed` there is `doc.unknown_key` (`numbers.md` 7.1, `rules.md` 4 and 5). Mixed by SplitMix64 (Steele, Lea and Flood, 2014) as in the carried-over seed derivation; byte order in `numbers.md` 7.2. | numbers |
| `include` | list of strings | Libraries, by name, never by path; each adds its kinds to the one kind namespace. A name is looked up in `lib/` beside the world file, each `--lib` root, each `VIA_LIB` entry, then the shipped root; first match wins (`documents.md` 4). Two libraries that declare one kind are `identity.duplicate_id`. Versions of a library: (open), decided by the first shipped library change that breaks a world, no later than M7. | documents |
| `pack` | string | The pack that binds asset ids: a path if it holds `/` or ends in `.toml`, else a name looked up as `assets.md` 1.2 says. A world never names an asset file (principle 6). Swapping it swaps the look and the facts the look carries (size, footprint, mounts), and what follows settles and is reported; nothing the author wrote changes (R30). | assets |
| `[layer.<id>]` | table | One document of the world: `file`, `owner`, `rank`. The world file's own text is the layer `world`. | documents |
| `datum` | string | What the world's height zero is, by name (`"sea"`). Two worlds with one datum join with no lift. Default none. Lesson (TODO): `atlas` needed a lift found by eye. (M4) | composition |
| `file` | string | A path relative to the file that names it: on a layer, an import or a field. In a pack, an asset's or material's `file` (and `detail`) resolves against `root`. A field's `file` is a declared outside input of the graph under principle 7, not an asset, so principle 6 does not forbid it (R30). | documents |
| `owner` | string | Who answers for a layer, free text. The build does not check it; it travels in the chain of every diagnostic raised from that layer (`documents.md` 5). | documents |
| `rank` | integer | A layer's place, lowest first, unique. `world` is 0 unless written. A layer names only what is at or below its rank. | documents |
| `[let]` | table of formulas | Named values formulas read. Also `[field.<n>.let]` and `[kind.<k>.let]`. Resolved by dependency; a cycle is an error. | formulas |
| `remove`, `unset` | bool; list of strings | In a change body only: delete the entity or sub-table; delete these keys from it (2.5, `documents.md` 6.1). A layer never writes onto another document's entity, so it has nothing to remove. | documents |
| `chunk`, `[budget]` | length; table | Side of a chunk (`build.md` 5); limits per chunk, `triangles`, `instances`, `groups`, and `[budget.waive.<id>]` with `at`, the limits and a `reason`, raising them for one chunk (`build.md` 5.1). World file only; a change may write `chunk`, never `[budget]`. (M6) | build |

### Fields (`fields`, `formulas`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[field.<name>]` | table | Declares a field. Any name. | fields |
| `role` | string | What the core uses it for: `surface`, `material`, `keep_out`, or none. See the roles table. | fields |
| `type` | string | `scalar` (default) or `weights` (a weight per material). `volume` was dropped in M5 (`surfaces.md` 1.3): `field.type_unknown` with a hint naming kind surfaces. | fields |
| `base` | formula | The value before any row. Default 0. Excludes `file`. On a kind surface, its value (Kinds). | fields |
| `file` | string | Base read from a raster, with `channel`, `range`, `extent`, `outside`, `filter`. Formats: the `.npy` array file (M1) and PNG (M2), `fields.md` 4.1. | fields |
| `channel` | string | PNG only: `grey`, `r`, `g`, `b` or `a`, the one channel read. Default `grey` for grey pictures; required for RGB and RGBA. | fields |
| `range` | 2 numbers | PNG only: `[lo, hi]`, the values level 0 and the format's top level (255 or 65535) stand for, whatever the picture's own lowest and highest levels. Default `[0, 1]`. | fields |
| `extent` | 4 lengths | See Document. On a field with `file`: where the raster's corner samples lie. Default the world's `extent` (Document). | fields |
| `outside` | number | The value beyond the raster's extent. No default: required with `file`. | fields |
| `filter` | string | How the raster is sampled: `nearest`, `linear` (default), or `cubic` (M2). | fields |
| `unit` | string | The unit of the value, nothing more. Closed list: `m`, `deg`, `ratio` (`fields.md` 2.4). | fields |
| `[field.<name>.then.<id>]` | table | A row on the field's starting value: `value`, `mask`, `paint`, `order`. | fields |
| `value` | formula | On a row or effect: the new value where it applies. | fields |
| `mask` | formula | On a row or effect: its weight at a point, 0 to 1. Default 1. | fields |
| `paint` | name | On a row or effect of a `weights` field: the material it adds weight to, by `mask`. | fields |
| `order` | integer | On `then` rows and effects: their place where no earlier key orders them, lower first, default 0 (`authority.md` 4). | authority |
| `taxon`, `tags` | string; list of strings | Where it is filed (one path); marks that cut across (many). Same on assets. | assets |

| Role | Type | How the core reads it | Several fields with it |
|---|---|---|---|
| `surface` | `scalar` | The ground under every `at` and `on`; terrain export. | Exactly one at the top level: the terrain. A second is `surface.two_terrains`, from M1 and always (`fields.md` 2.1, `surfaces.md` 1). Every other surface is a kind surface (Kinds). |
| `keep_out` | `scalar`, 0 to 1 | A scatter multiplies its density by `1 - keep_out` itself; a formula does not repeat it. | The maximum over all of them. |
| `material` | `weights` | Material weights handed to the loader (an engine's terrain layers). | At most one (`field.role_twice`, `fields.md` 2.1). |

Any other combination of role and type is an error. A role the build needs and the world lacks
(`surface`, once anything is placed) is an error, and `diagnostics.json` is still written.

| Word | Meaning | Chapter |
|---|---|---|
| entry | One contribution to one field's value: a `then` row (written or returned by a step), or one (effect, feature) pair on each field the effect writes. A field's value is its base, then its entries in one total order (`authority.md` 4). Not a change: a change is a difference over the world's text. | authority |

How a field's value is built: the base, then every entry, in one total order per field that
`authority.md` 4 fixes. In short:

1. **The head**, every `then` row, written or returned by a step, before every effect
   (`authority.md` 4.1): by `order`; then layer rank (a step's rows take its layer's); then the
   row's place name, bytewise (its id, or `<step>#<id>` for a step's row).
2. **Effects** (`authority.md` 4.2): by authority (derived, shaped, anchored) across the whole
   world; then nesting (`authority.md` 4.3); then `order`; then layer rank; then the feature's place
   name, then the effect id.

Ties within one tier are R29's: nesting, then `order`, then layer rank, then id bytewise; document
order never decides. A step's rows and a field read from a `file` are rows like any other. The
placement of the head is ours; `authority.md` 4 is the source and this summary follows it.

### Features (`geometry`, `authority`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[feature.<id>]` | table | Declares a feature. Its keys: 2.3. | geometry |
| `kind` | name | Its kind. Without one it is a guide: a shape that does nothing, a line to measure from or an outline to plant in. | authority |
| `authority` | string | `derived`, `shaped`, `anchored`. On a kind: its features' default, itself `derived` by default. On a feature: overrides its kind's. | authority |
| `at` | point, or point with a height | A coordinate in the frame of the table it is in: the world's, or a set's for an item. Plan only: height comes from the surface beneath (`surfaces`). On an instance, a pin and a point feature a third number, a height in metres, says which kind surface that is where one lies over another: the one whose height there is nearest (`surfaces.md` 4.1); it sets no height. | geometry |
| `on` | inline table | A place on a named or selected thing: see Placement. | geometry |
| `path` | list of points and names | A polyline. With `starts_at` / `ends_at`, every point other than the ends those give. An entry may name a place, as `starts_at` does (`derived.md` 3). | geometry |
| `region` | list of points | A closed polygon. Read counter-clockwise; `t = 0` is its first written point. | geometry |
| `where` | formula | A region written as a condition: where the formula is above 0 (a yes/no means where it is yes). Every piece is kept, with its holes; a piece smaller than one grid cell is kept and reported (`geom.mask_tiny`, info). The only piece dropped is one whose rings have zero area after rounding to the 1 mm lattice (`geom.mask_dropped`, warning; `geometry.md` 3.7). | geometry |
| `smooth` | bool | Smooth a path through its written points by centripetal Catmull-Rom (Yuksel, Schaefer and Keyser, 2011). `t` is measured along the final curve. Default `false`; a kind cannot change it. Taken only with `path`, else `geom.smooth_not_path` (`geometry.md` 2.4). | geometry |
| `starts_at`, `ends_at` | name | The place a path begins or ends at. A path meets another thing at its ends or by `follows`, nowhere else. From M5 the place may be a kind surface: the end meets it at its own point (`surfaces.md` 3.3). | geometry |
| `holds` | point | With `where` only: keep the one piece that holds this point, such as a hollow filled to a level (M2). | derived |
| `route` | formula or table | A path through the written points at least cost over the posts (R16). A formula gives the positive cost per metre. A table also limits the grade on each edge (derived 3.1). | derived |
| `cost`, `elevation` | formula | In a route table, the positive cost per metre and the height in metres at each post. Both required. | derived |
| `max_grade` | number | In a route table, maximum absolute rise per horizontal metre, required. | derived |
| `rise_cost` | number | In a route table, the cost per metre of absolute rise, default 0. | derived |

Axes: `x` east, `y` north, metres; heights up. A `face` in degrees is a bearing: clockwise from
north, 0 north, 90 east. The loader maps these to the engine's axes. This convention is ours.

### Kinds, effects, kind surfaces and kind mounts (`authority`, `surfaces`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[kind.<name>]` | table | Declares a kind, in a library. The core names no kind. | authority |
| `authority` | | See Features. | authority |
| `defaults` | table | Attribute values its features have unless they write them. Declares each attribute. | authority |
| `requires` | list of strings | Attributes each of its features must write. Declares each too. | authority |
| `radius` | length | Distance beyond which a thing does nothing. On a kind or effect: its effects are not evaluated beyond it. On a clear: nothing beyond it is removed. In `clump`: the disc members fall in, or the reach of `around`. | authority |
| `exit` | bool or list of strings | `true`: its point features are exits, places where something leaves the world. A list names the kind's attributes an answer must match (challenge 55: `width`). The core owns this flag and the word (R9); the library owns the kind's name. | composition |
| `output` | string | A name under which the build hands this kind's features to the loader (bookmarks, map icons). Any id, chosen by the library; the core gives it no meaning and knows no value of it. Kinds with one output share one list in the manifest's `outputs` (`build.md` 9.2). | build |
| `names` | list of strings | The attributes whose values are place names, each declared in `defaults` or `requires` (`authority.names_undeclared` otherwise). Each value is resolved and direction-checked as `on.ref` is, and written to `features.json` resolved (`authority.md` 1.2). Ford's `bookmark` kind needs it in M1. | authority |
| `[kind.<k>.effect.<id>]` | table | One change to fields near each feature: `field`, `value`, `mask`, `paint`, `radius`, `max_change`, `order`. | authority |
| `field` | string | On an effect: the fields it writes, as `role:<role>` or `tag:<tag>`, never by name, so a library works with whatever the world calls its fields. It writes every world field that matches; never a kind surface. | authority |
| `max_change` | formula | The most an effect may move a value at any point: a per-feature formula, 0 or more, that may read attributes but not `v`, `d`, `sd` or `t` (`formulas.md` 6.1). Past it is `authority.max_change` (error, principle 3), and the entry is still applied in full (`authority.md` 2.2). | authority |
| `[kind.<k>.surface.<name>]` | table | A bounded surface every feature of the kind owns: `base` (its height, a per-point formula), and `bound` on a path owner. Named `<feature>.<name>`. No `then` rows, no tags; no effect writes it. Key words pending `surfaces.md` Open 1. | surfaces |
| `bound` | formula | On a kind surface of a path owner: the strip's half width, metres, a per-feature formula above 0. A region owner has none; a point owner owns no surface (`surface.owner_shape`). | surfaces |
| `[kind.<k>.mount.<name>]` | table | A place every feature of the kind has (a deck's two ends): `t`, `offset`, `face`, `surface`, `meets`, `connector`. No `at`. Named `<feature>.<name>`; shares one namespace with the kind's surfaces. | surfaces |
| `surface` | name | On a kind mount: the owner's kind surface it lies on. Default the terrain, which the world owns (R31). | surfaces |
| `meets` | name | On a kind mount: another mount of the same kind. Every meeting is a pair of mounts; a path that ends at a place meets that place's default mount (R31, `surfaces.md` 3.3). | surfaces |
| `connector` | string | On a kind mount, on a kind (its path ends') and on an asset mount (`assets.md` 2.7): what joint it is, a free word compared only for equality (M5, `surfaces.md` 3.4). | surfaces |
| `cut` | formula | On a kind surface (M5): metres above the surface in which the terrain's export is cut, a per-feature formula, 0 or more (`surfaces.md` 1.3, `build.md` 6.5). Absent: no cut. | surfaces |
| `material` | name | On a kind surface (M5): the pack material its mesh carries (`build.md` 10). | surfaces |

| Word | Meaning | Chapter |
|---|---|---|
| attribute | A key of a feature that its kind declares, in `defaults` or `requires` (`authority.md` 1.1). | authority |
| name attribute | An attribute listed in its kind's `names`: its value is a place name, not text (`authority.md` 1.2). | authority |

On a kind mount, `face` is a number only: degrees clockwise from the owner's direction of travel at
`t` (`surfaces.md` 3.1). The "word without `on`" rule does not reach it; a word there is
`surface.mount_face`.

### Placement (`geometry`, `rules`, `identity`)

One grammar for features, instances, sets, rules and hand edits.

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `at` | | See Features. | geometry |
| `surface` | name | On a placement by `at` (an instance, a set, a point feature) or a scatter (M5); not on a run, which is always `on` (`surfaces.md` 4.1): the kind surface, `<feature>.<surface>`, it stands on instead of the terrain. Not with `on`, nor with a height in `at` (`surface.placed_twice`). `surfaces.md` 4.1. | surfaces |
| `on` | `{ ref, t, offset }` or `{ of, class, near, t, offset }` | On an authored thing by name (`ref`), or on a produced thing selected by a point near it (`of`). Never both (`identity.on_both`). Runs take `span` in place of `t`. Scatters take no `on`: they use `within`. | geometry |
| `ref` | name | In `on`: the place name it is placed on (2.1): a feature, an instance, a mount, a path end, a set item, an import's place. Never a produced name (`identity.key_in_text`). | geometry |
| `of` | name | In `on` or `within`: the maker selected from, by its id. | identity |
| `class` | string | In `on` or `within`: one class of the maker's output: `instance`, `junction`, `edge`, `area`, `cell`, `rest`, `piece`, `feature`, `field` (open: needs ruling, R21; `fields.md` 7), `row` (`identity.md` 2.3). `field` and `row` have no place: selecting one is `identity.no_place`. Needed when the maker's output has more than one class (`identity.of_ambiguous`). | identity |
| `near` | point | In `on` or `within`: the selection resolves to the candidate of `class` nearest this point, in the frame of the table it is in. | identity |
| `t` | number | Fraction along, 0 to 1. Outside that range is `geom.t_range`. | geometry |
| `span` | 2 numbers | On a run: `[from, to]`, fractions along, `0 <= from < to <= 1`. In `follows`: `geometry.md` 4. | rules |
| `offset` | length | Distance to the left of the direction of travel. Default 0. | geometry |
| `face` | number or string | Which way the thing looks: a bearing (Features), or one of `along`, `toward`, `away`, relative to `on` (`geometry.md` 2.6, a closed list). A word without `on` is `geom.face_needs_on`. On a thing with a facing, a number is added to the host's facing (`rules.md` 3.3). | geometry |

| `on` resolves to | `t` | `offset` |
|---|---|---|
| a path, or a produced edge or path feature | Fraction of arc length from its start. | Left of travel from start to end. |
| a region, or a produced area, cell, rest or piece | Fraction of the outline from its first point (a produced region: its least vertex), counter-clockwise. | Left of travel, so inward. |
| a point, an instance, a mount, a path end or a set item | Error: no length (`geom.no_length`). | Error: no length. To stand beside it, place a set on it: the set's items take `at` in its frame (`rules.md` 3.2). |

### Instances and sets (`rules`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[instance.<id>]` | table | One asset or set placed by hand: `asset` or `set`, `at` or `on`, `face`, `scale`, `tint`, `ground`, `margin`. | rules |
| `asset` | name | An asset id the pack binds. | assets |
| `set` | name | A set to place, in place of `asset`. On a set item: a nested set. | rules |
| `[set.<id>]` | table | A template placed as one unit wherever an instance or run names it. Each `[set.<id>.item.<name>]` has `asset` or `set`, `at` (in the set's frame), `face` (added to the set's), `scale`, `tint` (multiplied by the placing thing's). An item is named `<instance>.<name>`. | rules |
| `scale`, `tint` | number, or 2 numbers on a scatter | On an instance, run or set item, the value (default 1). On a scatter, a number fixes it and `[lo, hi]` draws each instance's value: the pair rule, which covers `scale`, `tint` and `clump.members`; elsewhere a pair is `place.range` (`rules.md` 1.1). | rules |
| `ground` | name | A kind: the instance's footprint is also a feature of that kind, grown by `margin`, named `<instance>.ground`. | rules |
| `margin` | length | How far `ground` grows the footprint. Default 0. Only with `ground`. | rules |

### Rules (`rules`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[run.<id>]` | table | An `asset` or `set` repeated along a path or outline, or a list of `assets` laid along it, one for each member: `on = { ref, span, offset }` or `{ of, class, near, span, offset }`, `count` or `spacing` (with `assets` the list is the count: never `spacing`, and a `count` only equal to the list's length), `ends`, `face`, and `scale`, `tint`, `ground`, `margin` copied to every member. No `seed`. | rules |
| `count` | integer | How many. A literal, never a formula. | rules |
| `spacing` | length | Distance between neighbours. On a scatter: the side of a lattice cell. | rules |
| `ends` | string | On a run: `"half"` (default), a half step free at each end; `"both"`, a member at each end. | rules |
| `[scatter.<id>]` | table | A density turned into instances: `assets`, `spacing`, `jitter`, `density`, `within`, `scale`, `tint`, `clump`, `seed`. | rules |
| `jitter` | number | On a scatter: the share of the lattice cell a candidate may move across, 0 to 1. Default 0.8. Read exactly in millionths (`numbers.md` 3.3). | rules |
| `assets` | list | The assets a rule places. On a scatter: choices, each an asset id, `@<taxon path>` or `{ id, weight }`. On a run: an asset id for each member, in station order, and nothing else (`rules.md` 5, R68). A value, replaced whole. | assets |
| `id`, `weight` | name; number | In an `assets` choice: an asset id or `@<taxon path>`, and its weight (default 1), read exactly in millionths (`numbers.md` 3.3, `rules.md` 7.4). | rules |
| `density` | formula | 0 to 1 at each point. | rules |
| `clump` | inline table | How instances gather by cause (R5). One of two forms: `members`, `radius`, `shrink`; or `around`, `radius` (`rules.md` 7.3). A value, replaced whole. | rules |
| `members` | integer, or 2 integers | In `clump`: how many members each parent gets, 0 or more; a pair is drawn. | rules |
| `shrink` | number | In `clump`: members' scale is multiplied by `1 - shrink`, 0 to below 1. Default 0. | rules |
| `around` | name | In `clump`: a producer whose held output new instances grow beside. | rules |
| `within` | name or `{ of, class, near }` | The region a scatter is confined to: a region feature, a footprint feature, or a selected `area`, `cell`, `rest` or `piece` (`identity.md` 3). Never a produced name. | rules |
| `seed` | | See Document. | numbers |

### Networks and cells (`geometry`, `identity`)

Two makers with no domain noun (R13, M3): what their areas and cells are for is said by the kind a
library gives them. Both are named in `of` and `within`; neither is a producer (`by` never names one).

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[network.<id>]` | table | The paths and region outlines its `from` selects, noded, with the junctions, edges and areas between them (`geometry.md` 8.1): `from`, `within`, `kind`. | geometry |
| `from` | list of names and `kind:` selectors | On a network: the features noded, each one source: a path or region feature by id or place name, or every path and region feature of a kind, a step's included. A point named is `geom.network_point`. | geometry |
| `within` | | See Rules. On a network: the region feature whose outline clips it. On a cells table: the regions divided: a network's id (every area of it), a region feature, `kind:<k>`, or `{ of, class, near }`. | geometry |
| `kind` | | See Features. On a network or a cells table: the kind every area or cell takes, as a region feature of that kind. Default none: guides. | geometry |
| `[cells.<id>]` | table | Regions divided into cells along their frontage (`geometry.md` 3.6, 8.2): `within`, `frontage`, `spacing`, `depth`, `min_length`, `min_area`, `kind`. | geometry |
| `frontage` | list of names and `kind:` selectors | On a cells table: the sources whose sides the cells face; on a region feature, its outline when it is itself selected. Default every source. | geometry |
| `spacing` | | See Rules. On a cells table: the least length of a cell along its frontage; a stretch of length `L` holds `floor(L / spacing)` cells, evenly. | geometry |
| `depth` | length | On a cells table: how deep the cells reach from their frontage, above 0. | geometry |
| `min_length`, `min_area` | length; number | On a cells table: a cell shorter along its frontage, or smaller in square metres, merges into its neighbour. Default 0. | geometry |

### Hand edits (`identity`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[change.<name>]` | table | A difference shaped like the world, merged on request (2.5). A change file holds the same tables at its top. | documents |
| `[pin.<id>]` | table | Places one `asset` using `at` or `on`, with optional `face` and `by`. The `set` key is reserved. | identity |
| `[clear.<id>]` | table | `at` or `on` with `radius`; or `region`; or `on` a region (a region feature, or an `area`, `cell`, `rest` or `piece` selection) without `radius`; and `by`. | identity |
| `[lock.<id>]` | table | Reserved for area replay (`identity.md` 4.4). The parser rejects this table. | identity |
| `by` | list of names | The producers an instance came from, or a hand edit speaks to: run, scatter or step ids, never a set (`identity.not_a_producer`). On a hand edit, default every producer in its own layer or below; naming one in a higher layer is the upward-reference error (`identity.md` 4.1). | identity |

- A pin places its instance and removes every instance of the producers in `by` whose footprint
  overlaps its own on the same level (`identity.md` 4.2). A clash with any other producer warns about both
  (R13: a pin inside a building is reported). A pin inside a clear, or where `keep_out` is above 0,
  is a warning naming both; inside a clear the later edit wins and says so (R31). Two pins whose footprints overlap are an error.
- A clear removes every instance of the producers in `by` whose origin lies within `radius` of its
  place, inside its `region`, or inside the region it is `on` (`identity.md` 4.3). Generated features stay.
- `pin.set` and `[lock.<id>]` both raise `doc.not_yet`. The CLI has no `via lock` command.
- Hand edits are intent at a place, never against a generated name (R3). Produced names exist for
  the change report, diagnostics and the command line.

### Imports and composition (`composition`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[import.<id>]` | table | A world built apart, placed in this one by name (R8): `file`, `at` or `on`, `face`, `seed`, `changes`, `footprint`, `blend`, `authority`, `lift`, `max_grade`, `give`. `at`, `on` and `face` place its frame as an instance's; `seed` replaces its world seed; `authority` is the tier of its ground in this world. It resolves asset ids with its own pack. | composition |
| `changes` | list of names | Changes applied to the imported world, each read as `--change` reads one, from the import's folder. | composition |
| `footprint` | name or list of points | The ground a thing covers. On an asset: its outline in its own frame. On an import: the region of it that is brought. | assets |
| `blend` | formula | The weight, 0 to 1 per post, the import's ground has. Default `1`. Reads `d` (inward from the footprint's outline), `x`, `y` and `<import>.<field>`. | composition |
| `lift` | length | Metres added to an import's `surface` field when its datum and the parent's differ or are not declared. | composition |
| `max_grade` | number | On an import: the seam check's limit, rise over run between neighbouring posts across the join. Default 0.5. | composition |
| `give` | table of names | `{ <name> = "<ours>" }`: hand down a region, a field, a `kind:<name>` selection or a number (R11). | composition |
| `[given.<name>]` | table | What a world accepts from a parent: `accepts`, `default`, `kind` (the world's own kind that given features take). | composition |
| `accepts` | string | `region`, `field`, `features` or `number`. | composition |
| `default` | formula, number, name or selector | On a given: what it is when no parent gives it. Required for `field` and `number`. | composition |

### Steps (`protocol`, `graph`)

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `[step.<id>]` | table | Declares a step in the layer it writes to; it reads that layer and those below (R21). | protocol |
| `when` | string | `generate`, `lint` or `export` (R22). A lint or export step reads the finished build (R29). | protocol |
| `command` | list of strings | The program and its arguments. Never a shell string, since quoting differs on Windows (R20). An element may be `lib:<library>/<path>` (Selectors). | protocol |
| `worker` | bool | `true`: the step speaks the protocol on stdio and may call the engine; `false` (default): a plain command. | protocol |
| `params` | table | Handed to the step unread. Any keys. On an asset or material: handed to the loader unread. | protocol |
| `inputs` | list of strings | Outside files or folders whose change re-runs it (principle 7). | graph |
| `for_each` | selector | Run once per item: `"kind:<name>"`, the one form (`protocol.md` 1.2). | graph |
| `checks` | list of strings | On a lint step only: the generate steps whose stated facts it checks after they run (R14, R31). | derived |

| Word | Meaning | Chapter |
|---|---|---|
| stated fact | A feature written in text whose tier is `shaped` or `anchored`: what a simulation step must honour, and a lint with `checks` checks (`derived.md` 5). | derived |

Command: `via step commit` writes committed step results to `gen/` (`protocol.md` 7.1).

### Pack (`assets`)

A pack is a document users write. It may name files; a world may not (principle 6).

| Key | Takes | Meaning | Chapter |
|---|---|---|---|
| `root` | string | The folder every file of the pack is found under, relative to the pack file. Default the pack file's folder. | assets |
| `[defaults]` | table | Values for declared facts every asset takes unless it, or a taxon above it, writes them. | assets |
| `[taxon."<path>"]` | table | One entry of the pack's taxonomy, keyed by path (the exception to R1). Key: `defaults`. | assets |
| `shared` | table | In `defaults` only, of a taxon or the pack: what the assets filed there state once (a kit's module, its wall's thickness). Any keys; read by the core for nothing; reaches every asset at or below the taxon, the nearest taken whole. Never on an asset. | assets |
| `[asset.<id>]` | table | One asset, with exactly one source marker: `file` (a model, M2), `primitive`, or `engine = true`. Keys per source: `assets.md` 2.2. | assets |
| `engine` | bool | `true`: an engine-made asset, made by the loader from `params`. | assets |
| `primitive` | string | One of `assets.md` 6's shape words. | assets |
| `detail` | list of strings | On a model: lower-detail copies of `file`, finest first, relative to `root` (M2). | assets |
| `size` | 3 lengths | `[x, y, z]` in the asset frame, each above 0. | assets |
| `triangles` | integer | Triangle count, 0 or more. Written on an engine-made asset; fixed or measured otherwise. | assets |
| `front`, `up`, `pivot` | string | On a model: its front and up axes (`"+z"`, `"+y"` by default), and the rule that puts the pivot (`base_centre`, `base_corner`, `origin`) (`assets.md` 2.3). | assets |
| `solidity` | string | `solid`, `passable` (M5) or `none`: whether the footprint is claimed; `passable` claims it as `solid` does and tells a walk it may pass (`surfaces.md` 4.4). | assets |
| `collision` | string | `none` (default), `box`, `hull` or `mesh`: what the engine makes the instance collide as. The core never reads it; the loader maps it (M2). | assets |
| `sink` | number | How far an instance is lowered below its placing point, metres. Default 0; may be negative. A height, so not a length (`assets.md` 2.4). | assets |
| `max_relief` | number | The largest difference in surface height under the footprint the asset tolerates, metres, 0 or more. No default: without it nothing is checked (`place.relief`). | assets |
| `colour` | 3 numbers | On an asset or material: linear red, green, blue, each 0 to 1. Required on a material. | assets |
| `repeat` | number | On a material: metres one repeat of its `file` covers, above 0. Only with `file`. | assets |
| `[asset.<id>.mount.<name>]` | table | A named place on an asset: `at`, `face` in the asset's frame, `connector`, `rise`. Named `<instance>.<name>`. No `t`, `offset` or `surface`. | assets |
| `rise` | number | On an asset mount: metres the mount stands above the surface its instance stands on; default 0 (K9, R75; `assets.md` 2.7, `surfaces.md` 3.2). Not on a kind mount. | assets |
| `[material.<name>]` | table | A material `paint` names: `colour`, `file`, `repeat`, `params`. | assets |
| `[include.<prefix>]` | table | Another pack taken in whole: `pack`, a path from this pack file. Its asset `<id>` is `<prefix>_<id>` here (`assets.md` 2.8, F6). | assets |

Pack terms (`assets.md`): **declared fact** (written in the pack), **measured fact** (read from a
model by the build), the **facts file** (measured facts kept by `via pack accept`), **stand-in** (a model
asset drawn as a box of its accepted facts when its files are absent, M2). Commands: `via pack check`, `via pack list`, `via pack
accept`.

### Checks (`diagnostics`, `graph`, `identity`)

| Word | Meaning | Chapter |
|---|---|---|
| diagnostic | A record with `severity` (`error`, `warning`, `info`), `code`, `subject` (the thing at fault, as an address), `message` (what is wrong, one sentence), `hint` (what to change), a location (`file`, `line`, `column`, `bytes`, or `argument` for a command-line fault), and where they apply `chain`, `position`, `related`, `data`, `count`, `occurrences`, `failed_on` (`diagnostics.md` 1). | diagnostics |
| code | `group.name`. A step's own codes are `step.<id>.<name>`. `via explain CODE` says what to change; a step declares the text for its code with `explain` on its first `diag.emit` (`protocol.md` 3.3). | diagnostics |
| lint | A step at `when = "lint"`. Every check beyond the core's own is one. | diagnostics |
| change report | For each change: every feature, instance (by hand or produced), footprint feature and field it touched, as added, removed, moved, swapped or changed. Moved: any change in integer millimetres or in facing. Swapped: another asset. Changed: another value that is not position, facing or asset (scale, tint, kind, an attribute). For a field, the region whose samples changed. Each report entry names its cause: the edited key, or the reference it followed. Kind surfaces and kind mounts move with their owner and are not report entries of their own. The graph supplies changed regions and causes (`graph.md` 6.4). | identity |

### Selectors and forms (`identity`)

| Form | Meaning | Chapter |
|---|---|---|
| `kind:<name>` | Every feature of that kind, as one collection. | identity |
| `role:<role>`, `tag:<tag>` | Every world field with that role or tag. Never a kind surface. | fields |
| `@<taxon path>` | Every asset of the pack filed at or under that path. | assets |
| `{ of, class, near }` | The produced thing of that class, from that maker, nearest the point. The only way text points at a produced thing (R3). | identity |
| `<id>.start`, `<id>.end` | The two ends of a path. A point feature is a place by its own id. | identity |
| `<instance>.ground` | An instance's footprint feature (`rules.md` 2.1). | rules |
| `<import>.<place>` | A place inside an import (`a.quay_road.end`, `a.west_gate`), through nested imports too (`a.b.<place>`). Never its coordinates (R8). `<import>.footprint` is its footprint as placed; in a formula, `<import>.<field>` is its finished field. | composition |
| `given:<name>` | In a fill: the features a parent gave under `[given.<name>]`, or its default. | composition |
| `lib:<library>/<path>` | In a step's `command`: a file in a library named in `include`, resolved in that library's folder (`protocol.md` 1). | protocol |
| `<maker>#<place key>` | A produced name. **Never written in text** (R3, `identity.key_in_text`). It appears only in diagnostics, the change report, the command line and the messages between the engine and a step. | identity |

### Produced names (`identity`)

| Word | Meaning | Chapter |
|---|---|---|
| place key | Where a produced thing is, built from integers that describe its place and the names of what it is made from, never from a counter. Matches `[a-z][a-z0-9_]*`, at most 64 bytes. | identity |
| class | What sort of produced thing it is; the closed list is the `class` key's (Placement, `identity.md` 2.3). | identity |
| ordinal | A key's last part: a thing's position among exactly those that share every other part. Fixed before any filtering. | identity |
| lattice index | The `(i, j)` a scatter candidate was drawn for, which its key holds, so jitter never renames. | identity |
| junction | A point where a network's paths meet (`geometry.md` 3.2), named `<maker>#j...`, class `junction`. | geometry |
| frontage | One source path on one side, along which cells are cut. | geometry |
| stretch | A part of a frontage between corners. | identity |
| anchor | The key of the last junction at or before a stretch's start. | identity |

## 4. Owed words (R13, R16, R18, R25)

Mechanisms the doctrine owes in core. Each word is fixed here; where its syntax is still (open), the
chapter named decides it, for M1 track A unless said.

| Word | Meaning | Chapter |
|---|---|---|
| `follows` | A path written along another feature (R18): `follows = { ref, span, offset }`, decided in `geometry.md` 4; M1, `span` included. | geometry |
| network | Paths noded where they cross, with the areas between them (R13). A maker, declared by `[network.<id>]` with `from` naming features or `kind:` selections (Networks and cells; `geometry.md` 8.1, decided in M3, R33). | geometry |
| area | A region bounded by a network's paths, named `<maker>#<place key>`, class `area`. Not `face`, which is orientation. | geometry |
| cell | One part of a region divided along a frontage (R13, R23), named `<maker>#<place key>`, class `cell`; what lies deeper than a cell's depth is class `rest`. The place key of a name is not a cell. | geometry |
| mount on a kind | `[kind.<k>.mount.<name>]` (Kinds): a place every feature of the kind has, such as a deck's two ends, so two surfaces meet at a pair of mounts (R25, `surfaces.md` 3.1). | surfaces |
| kind surface and bound | `[kind.<k>.surface.<name>]` with `bound` (Kinds): a bounded `surface` owned by each feature of a kind, over its strip or region (R25, `surfaces.md` 1). "Owner" is prose only; `owner` is taken by layers. | surfaces |
| `passes` | The places a main way passes, by name (R16). A ways library attribute, not core; the core gives a route over a cost field (R23). | (library) |
| `hosts` | Dropped in M5: folded into kind surfaces (`surfaces.md` 1.3). A roof garden is a kind surface; its trees a scatter with `surface`. | surfaces |

## 5. Not in M1

This historical table lists the original milestones for words rejected in M1. The current parser
still reserves `[lock.<id>]` and `set` on a pin. See Hand edits in section 3 for current support.

| Words | Milestone |
|---|---|
| `worker = true` (`worker = false` is accepted in M1); `when = "generate"`; `clump` and its `members`, `shrink`, `around`; a model asset's `file` and `detail`; a field `file` naming a PNG, `channel`, `range` (PNG fields); `filter = "cubic"`; class `feature`; `for_each`; `checks`; `holds`; `route`; `collision` | M2 |
| `[set]`, `set`, `[run]`, `count`, `span` on a run (`span` in `follows` is M1, `geometry.md` 4), `ends`, `[lock]` and its record, `[network]`, `[cells]` and their `from`, `frontage`, `depth`, `min_length`, `min_area` (`geometry.md` 8), classes `junction`, `edge`, `area`, `cell`, `rest`; `[kind.<k>.surface.<name>]`, `bound`, `[kind.<k>.mount.<name>]` and its `surface`, `meets` (kind surfaces and mounts at M3 once the lead accepts `surfaces.md` Open 2; the plan's M3 rows 34, 38 and 63 need them) | M3 |
| `[import]` and its keys (`changes`, `footprint`, `blend`, `lift`, `max_grade`, `give`), `[given]`, `accepts`, `default`, `exit`, `datum`, the selector `given:<name>` | M4 |
| `connector` on an asset mount, `solidity = "passable"`, `cut` and `material` on a kind surface, `surface` on a placement or a scatter, a kind surface as `starts_at` / `ends_at` (`type = "volume"` and `hosts` were dropped instead, `surfaces.md` 1.3) | M5 |
| `when = "export"` (`chunk` and `[budget]` arrived in M6 slice 1, `build.md` 5, 5.1) | M6 |

A second top-level `surface` field is not here: it is `surface.two_terrains` in every milestone.

## 6. Spike word to v1 word

| Spike | v1 | Why |
|---|---|---|
| `[[feature]]`, `[[instance]]`, any `[[x]]` | `[feature.<id>]`, `[instance.<id>]`, `[x.<id>]` | R1 |
| `[world]` keys | top-level keys | One table less. |
| `[params]` | `[let]` | Same word as field and kind `let`. |
| field `clear` | field with `role = "keep_out"` | `clear` is the hand edit. |
| deck `clear` | `headroom` (library attribute) | As above. |
| kind or effect `reach` | `radius` | `reach` is the walking lint. |
| `at` as a fraction along a field row | `t` | `at` is a coordinate only. |
| `on.feature` | `on.ref` | It names things that are not features (principle 9). |
| `on.t` | `t` | Unchanged. |
| run `from` / `to` | `span = [from, to]` | `t` is one number. |
| `slide` | dropped | `t` says the same. |
| step `at` | `when` | `at` is a coordinate only. |
| step `run` | `command`, an argument list | `run` is a rule. |
| step `after` | the layer the step is declared in | R21. |
| field `layers` | `[field.<f>.then.<id>]` | `layer` is a document. |
| field `type = "material"` | `type = "weights"` | `material` is a role. |
| `base = "file"` | `file` alone | One key per source. |
| field `unit` (switched on anchor comparison) | `unit` (a unit only); anchors always compared | Principle 3: a clash between firm decisions is never silent. |
| effect field `#tag` | `field = "tag:<tag>"` | One selector form. |
| `check_where` | dropped | `max_change` is a per-feature formula and an error (`authority.md` 2.2). |
| instance `kind`, `margin` | `ground = "<kind>"`, `margin` | An instance has an asset, not a kind. Its footprint feature is the place `<instance>.ground`. |
| instance `mount` (height above the floor) | dropped | Height comes from the surface beneath (R25). `mount` now names a place on an asset or kind. |
| `in` (a room id) | building library attribute | Principle 5; floors are surfaces (R25). |
| `group` (no overlap test between members) | dropped | Pins and producers settle overlap; (open) if a case needs it, decided in `rules`. |
| `scatter.id` written on instances as `by` | `by` | Same meaning, widened to every producer (run, scatter, step). |
| `labels` | `tags` | `taxon` one place, `tags` many. |
| `[[part]]`, master | `[import.<id>]`, parent | "Part" collides with building part. |
| `after = "parts"` | Dropped: a layer ranked above the layer that declares the import (`composition.md` 6.5) | Rank already orders entries and what a step reads. |
| part seam `apron`, `max_step`, `joins_at` | `blend`; `max_grade` and the seam check; an exit answered by name | R8, R10: the join blends by a rule the user may replace (`composition.md` 6, 7). |
| part `expects` | `datum`, exits, the seam check, or a library lint | Principle 5: what a part expected was never compared (`composition.md`). |
| part `pack` | The import's own `pack` | A world looks the same placed; one binding per id (`composition.md` 10). |
| `atop`, `beside`, `against`, `along`, `yaw`, `turn` | `on = { ref, t, offset }`, `face` | One placement grammar. |
| `joins` | `starts_at`, `ends_at` | A join is an end at a named thing. |
| `over` | dropped | Principle 3: a clash between anchors is an error, never silenced. Its length also ordered effects, against 2.2. |
| `ellipse` | dropped | Write the polygon, or a library step makes one (principle 10). |
| `path3` | dropped (M5) | A path whose kind owns a surface (`surfaces.md` 6.4, 6.5). |
| `width` | library attribute | Four meanings in the spike. An exit's `width`: section 3, `exit`. |
| kind `map` | map library, through `output` | Principle 5. |
| kind `measure`, `encloses`, `opening`, `link`, `light`, `module_m` | library attributes (water, building) | Principle 5. |
| `[export] feature_attrs` | dropped | A step reads every attribute (R19b: no private door). |
| `[[kitrun]]` | building library rule | Not core. |
| `[[dress]]` | `[scatter.<id>]` with `within` | A scatter on a thing. |
| `[[flank]]` | an instance of a set, `on` a mount | A set placed on a mount. |
| set `items[].name`, `offset`, `turn` | `[set.<id>.item.<name>]`, `at` in the set's frame, `face` | R1; one placement grammar. |
| `<producer>#<key>` written in `ref` | `on = { of, class, near }` | R3: produced names are never written in text. |
| `[variant.<n>]`, overlay file | `[change.<n>]`, change file | One concept. |
| `--variant`, `--overlay` | `--change C`, repeatable: a path if `C` holds `.` or `/`, else a name (`build.md`, flags) | As above. |
| `[[override]]` | dropped | R3: a hand edit is intent at a place. |
| `[[pin]]`, `[[clear]]`, `[[lock]]` | `[pin.<id>]`, `[clear.<id>]`, `[lock.<id>]` (reserved) | R1. |
| hand edit `scatter` | `by` | Speaks to every producer, steps included (R13). |
| kinds `poi`, `bookmark` | library kinds with `output` | Principle 5. |
| `[[expect]]`, `[profile.*]`, `--lint reach` | review library lints | Principle 5. |
| `[look]` | the loader's own settings, passed through | Principle 12. |
| field names `height`, `ground`, `water` | any name with a role | Principle 5. |
| `[export] fields` | a loader option | Every field is exportable. |
| `seed = 1` on each rule | default: the rule's id | Fewer lines. |
| pack `[ground.<n>]`, `[surface.<n>]` | pack `[material.<n>]` | `ground` is the instance key; `surface` is the role (R25). |
| `[[level]]` | `storey` (building library) | `level` collides with a map. |
| portal part | an import placed `on` a mount | `portal` means culling in engines. |
| volume host `hosts` | dropped | A floor is a kind surface (`surfaces.md` 1.3). |

## 7. Library words and the deny-list

Words that belong to libraries under `lib/`, written as data in the same format a user writes:
road, lane, street, main way, crossing, ford, bridge, deck, river, beck, lake, water, shore,
district, square, axis, ward, lot, block, building, storey, room, door, window, stair, wall, roof,
pad, tree, plant, bookmark, poi, waterfront, expect, profile, reach, headroom, cliff, trail, wood,
spawn zone.

`exit` is not on the list: the core owns the flag and the word (R9); a library owns the kind's name.

The rule: **no core crate contains these nouns.** If the core must know one to work, the core is
missing a mechanism (principle 5). A core mechanism named after one is renamed, not exempted.

The test (plan, "How every milestone runs"):

- Covers `via-num`, `via-diag`, `via-doc`, `via-expr`, `via-geom`, `via-raster`, `via-graph`,
  `via-model`, `via-proto`, `via-cli` and `via-step`. It excludes `via-terrain`, the erosion
  library, which is library tier (R14).
- Reads identifiers and string literals, not comments. Identifiers split at `_`, `::`, each
  lower-to-upper case change, before the last capital of a run of capitals that a lower-case
  letter follows (`HTTPRoad` is `http road`, `BTreeMap` is `b tree map`), and around digits, which
  are dropped (`road2` is `road`), so no noun hides behind an acronym or a number; string literals
  split at every character that is not a letter. Words
  are lowercased. A hit is a whole word, or its plural in `s` or `es`; a two-word entry matches two
  words in a row.
- The machine-readable list is `spec/vocabulary.toml` (R33), which also lists every key of
  section 3. This section stays its source; the code checks hold the two equal.

Allowed in the core in one sense only. The test passes them; review checks the sense.

| Word | Allowed sense |
|---|---|
| `window` | An evaluation window over a field (doctrine section 7). |
| `axis` | A coordinate axis. |
| `block` | Blocking input and output; a block of code. |
| `wall` | Wall-clock time. |
| `square` | Squaring a number. |
| `tree` | `BTreeMap` (R19's ordered maps); a spatial index tree. |
| `expect` | Rust's `expect` on `Option` and `Result`. |
| `pad` | Padding bytes or text. |
| `lane` | A lane of a vector instruction. |
| `reach` | Reachability in a graph. |
| `crossing` | Where two segments or paths cross (geometry), as in `geom.self_crossing`, `geom.unowned_crossing`. |
| `profile` | A picture's colour profile, `field.file_profile`; a Cargo build profile. |

The list grows when a library adds a noun.

## 8. Colliding names

From `docs/ledger/names.md` section 25, and from review of this page.

| Word | v1 decision | Reason |
|---|---|---|
| part | `import` | "Part" means a piece of a building to everyone else. From M5 prose uses it in that everyday sense only: a placed thing in a thing with parts (`assets.md` 12, R42). It is no key. |
| level | Not a core key; the building library says `storey`. In the core's prose (`rules.md` 8.1, R40) "one level" means standing on one surface, the terrain counting with a kind surface it is let into; `level` as an attribute is a library's height in world metres (a storey's floor, `lib/ways` `interchange`; R37). | A level is a whole map in every engine; storey is the building-information term. |
| socket | Prose only: an asset mount another part or an accessory stands `on` (`assets.md` 12.1). The key is `mount`. | A modelling tool's word for a mount; not a second key. |
| state | Prose only: the same thing in another arrangement, said once by the statement that makes it (another asset, socket or item place); a pack files a whole-thing state as a `state:<word>` tag, a library convention. The core has no state (`assets.md` 10, 12.4; R42). | No flag beside the arrangement (principle 9). |
| accessory | Prose only: a change file that places a set on a named socket of its host (`assets.md` 12.3; R42). | A change and a set already say it (principle 10). |
| passable | A value of `solidity` (core): claims ground as `solid` does; only a walk reads the difference (`surfaces.md` 4.4; R41). | Not a library tag beside `solid`: one fact stated once. |
| along | `face = "along"` (core, `geometry.md` 2.6); dropped as a spike placement word (section 6); a review-library bookmark attribute naming a path to walk, read as text by the loader (`build.md` 15.1; R41). | Three senses, which principle 9 asks to part: (open), for the owner (R41). The bookmark's is a library word. |
| set | Kept as a core rule for a template placed by an instance or run. Prose says "collection" or "group" for the everyday sense. | The doctrine names it among the three rules. |
| portal | Dropped: an interior is an import placed on a mount. | Engines use portal for visibility culling. |
| layer | Kept for a document only; field rows are `then`. | An engine's terrain layer is a `weights` field with `role = "material"` here. |
| face | Orientation only. A region between a network's paths is an area. | Doctrine section 6 keeps `face` for orientation. |
| edge | A network edge (class `edge`); the world's edge of R9 and R10, always "the world's edge"; a graph edge, in `graph.md` only (its section 2, and the run report's `reason: "edge"`). | Three senses that prose must keep apart. |
| cell | One part of a divided region. A grid or lattice square is always "grid cell" or "lattice cell". Generated names use a place key. | One word, one meaning (principle 9). |
| node | The graph's unit of work only (`graph.md`). Where a network's paths meet is a junction. | One word, one meaning (principle 9). |
| producer, maker | A producer is a run, a scatter or a step; a maker is anything with produced names (a producer, a network, a cells table, a `where` feature). | `by` names producers only; selection names makers (`identity.md` 1). |
| where | A feature key only. A diagnostic's location is `position`; formulas have no `where`. | One word, one meaning (principle 9). |
| kind | Kept. | One of the eleven nouns; its meaning is stated above, which the ledger found missing. |
| pack | Kept. | It binds ids to files (principle 6); a bought bundle becomes usable by writing a pack for it. |
| deck | Library word (ways library). | A deck is a surface owned by a feature (R25); the core needs no word for it. |
| entry | A field entry (`authority.md` 4) unless qualified. A line of the change report is a "report entry" in prose; `identity.md` 5 says "entry" there, where the context is the report alone. | Two senses; the field's is the core term. |
| build | Kept: what `via build` writes, and the act. | The game's build is the engine's; we say "the game build" when we mean it. |
