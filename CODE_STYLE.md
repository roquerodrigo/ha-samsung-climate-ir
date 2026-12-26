# Code Style Guide

Style conventions for the `ha-samsung-climate-ir` project. Before committing,
run `uv run ruff format --check .`, `uv run ruff check .` and
`uv run mypy` — all must exit cleanly.
`uv run pytest` (with the 90 % coverage gate) follows.

**Always read this file before adding or restructuring code.**

## Language

- Code is written in **English**: file names, class names, function names,
  variable names, dictionary keys, identifier strings.
- The conversation language with the user can be Portuguese or anything else;
  what is committed to disk stays English.
- User-facing strings live in `custom_components/samsung_climate_ir/translations/{en,pt-BR}.json`
  only — never hardcoded in Python.

## Architecture in one paragraph

This integration has **no API client, no coordinator, no polling, no
authentication, no options flow and no repairs**, deliberately. It consumes
Home Assistant's native `infrared` domain: the entities change one assumed state
of the unit, and the whole of it goes out as one IR frame through an emitter
entity. State is **assumed** (IR is one-way) and restored across restarts. Do
not add coordinator/API scaffolding here; there is no upstream to poll or
authenticate against.

## File organization

- **The root of the integration holds only the modules Home Assistant looks up
  by name** (`__init__.py`, `config_flow.py`, `diagnostics.py`), plus
  `const.py`. Everything else lives in a package named after its concept:

  | Package | Holds |
  |---|---|
  | `climate/`, `switch/` | one entity per file, and `__init__.py` with `PARALLEL_UPDATES` and `async_setup_entry` |
  | `entities/` | `SamsungClimateIrEntity`, the base of every entity |
  | `flows/` | the form schema shared by the `user` and `reconfigure` steps |
  | `models/` | the data types, grouped by subject (`config/`, `diagnostics/`, `unit/`) |
  | `modes/` | the tables between the climate modes of Home Assistant and the protocol |
  | `protocol/` | the frame encoder and decoder, and the enum of each field |
  | `unit/` | the owner of the assumed state, its transitions, and its conversion to and from commands and stored data |

- **One top-level class per file, with no exceptions**: entities, models,
  TypedDicts and enums. A platform is a package even with a single entity.
- Group by concept, then by kind. Split a package that starts to mix two
  subjects, and do not repeat its name in the files inside it.
- A package re-exports in `__init__.py` what the outside uses, and outside code
  imports from the package. `models/` imports `unit/` only under
  `TYPE_CHECKING`, which keeps the packages free of import cycles.
- A helper function lives in the file of the class that uses it, or in a file
  named after what it does. `type` aliases live next to the model they
  describe; the JSON ones are in `models/json_types.py`.

## Models

- A model is a **clean value**: `@dataclass(frozen=True, slots=True)` with
  fields, and at most properties that only read them. No conversion inside it,
  no I/O and no Home Assistant.
- `SamsungClimateIrUnitState` speaks the vocabulary of the protocol. Entities
  translate it through `modes/`, and a change is a function in
  `unit/transitions.py` that returns another state.
- `TypedDict` only for what really is JSON: the entry data and the diagnostics.

## Entities

- **One class per entity.** Encode each entity's behaviour directly in its
  class, never in a generic class parameterized by an `EntityDescription`
  subclass with callable fields like `value_fn` or `action_fn`.
- **Every platform entity extends `SamsungClimateIrEntity`**, which holds the
  emitter, the unit and the device.
- **An entity holds no state of its own.** It reads the unit through properties,
  and changes it through `_async_change_unit`, which reports a failure as a
  translated error. Listeners write the state of every entity after a change.
- Every service handler validates its input before it changes anything:
  `async_set_hvac_mode` and `async_set_temperature` reject modes left out of the
  config entry via `_valid_mode_or_raise`.
- **Everything that describes an entity is declared in its class.** Only names
  and state labels live elsewhere, in `translations/`.

## Naming

- Public classes are prefixed with `SamsungClimateIr`; protocol classes with
  `SamsungAc`.
- Concrete platform entities end with the entity type:
  `SamsungClimateIrClimate`, `SamsungClimateIrReceiverClimate`,
  `SamsungClimateIrDisplaySwitch`.
- Private attributes / functions are prefixed with `_`.
- Avoid abbreviations; spell names out.

## Typing

**Strict typing. No generics, no `Any`.** Mypy (`uv run mypy`) enforces this.

Banned: `typing.Any`, `object` as a value type, bare `dict` / `list` / `tuple` /
`set`, `dict[str, Any]`, `Mapping[str, Any]`.

Required:

- Frozen dataclasses for the models and `TypedDict` for persisted JSON (see
  "Models").
- Named `type` aliases for recursive / shared shapes: `JsonPrimitive`,
  `JsonValue`, `JsonObject` in `models/json_types.py`.
- `frozenset[str]` / `tuple[str, ...]` for fixed string collections.
- `cast("TypedDictName", value)` at HA framework boundaries that hand us a
  permissive type (e.g. `entry.data` is a read-only mapping typed
  `Mapping[str, Any]`; it is cast to `SamsungClimateIrConfigData`).
- HA callback signatures that require `**kwargs` we do not consume are typed
  `**_kwargs: object` (see `switch/display_switch.py`) — the one place `object`
  is acceptable, because the values are never read.

## Properties and `__init__`

- **A fixed value is an `_attr_*` constant of the class; a value that can change
  is a `@property`.** `translation_key`, the units, the limits, the step and the
  fan, swing and preset modes are constants. `unique_id`, `device_info`, the
  HVAC modes (the user picks them) and the state are properties.
- **Never assign `_attr_*` in `__init__` or in a method.**
- A list that is constant lives in a module constant, such as `FAN_MODES` in
  `climate/unit_climate.py`, because Ruff refuses a mutable class attribute
  written in place (`RUF012`).
- When the body of `__init__` would only call `super().__init__(...)`, omit
  `__init__` entirely and let Python inherit the parent.

## Imports

- No `from __future__ import annotations`. Python 3.14 evaluates annotations
  only when they are read, so a name imported under `TYPE_CHECKING` needs no
  quotes. Quotes remain in `cast("Name", value)`.
- Relative imports (`from .module import …`, `from ..models import …`) are the
  convention, and `TID252` is ignored for the whole project.
- Move type-only imports into a `TYPE_CHECKING` block (Ruff `TC001`/`TC003`).
- `noqa` comments are reserved for unavoidable framework constraints (e.g.
  `# noqa: ARG001` on the unused `hass` parameter that HA's platform-setup
  signature requires). Document the reason inline if non-obvious. Never silence
  to "make ruff happy": fix the underlying code.

## Docstrings

- Every public class, function, method (including `@property`) and `__init__`
  has a docstring. Ruff enforces this via `D102`/`D107`.
- A single sentence is usually enough. Describe the *contract* or the *why*,
  not the obvious implementation.
- Module-level docstring at the top of every `.py` file.
- Avoid restating the type — the signature already does that.

## Comments

- Default to **no comments**. Add one only when the *why* is not obvious from
  the code: a hidden constraint, a workaround, a subtle invariant.
- Never describe *what* the code does — well-named identifiers handle that.
- **No section dividers** like `# --- helpers ---`. If a file needs visual
  separators, split it into multiple files instead.

## Logging

- Any module that logs uses the package-level `LOGGER` from `const.py`
  (`LOGGER: Logger = getLogger(__package__)`); never call
  `logging.getLogger(...)` ad-hoc.
- Use **lazy `%`-formatting**, never f-strings:

  ```python
  LOGGER.warning("Failed to decode signal: %s", exception)   # ✓
  LOGGER.warning(f"Failed to decode signal: {exception}")    # ✗
  ```

- `debug` for every frame sent or heard and every signal ignored, since a missed
  command leaves no other trace. Entity ids stay out of the log lines.

## Runtime data

`entry.runtime_data` is a `SamsungClimateIrData` (`models/runtime_data.py`),
which holds the `SamsungClimateIrUnitController`. Never store integration state
in `hass.data`: `runtime_data` is auto-discarded on unload.

## Errors

A send that fails raises `HomeAssistantError` with the `command_failed`
translation, and the assumed state stays as it was. Any new error the user can
see has its text under `exceptions.<key>.message`.

## Config flow / diagnostics

- `config_flow.py` carries the `user` and `reconfigure` steps, which share the
  schema in `flows/infrared_schema.py`. `reconfigure` prefills the current data
  and finishes with `async_update_reload_and_abort`.
- The flow sets **no unique ID**: the emitter is all that identifies an entry,
  and `_async_abort_entries_match` blocks a second one on it.
- There is no options flow: every setting is edited through reconfigure.
- `diagnostics.py` returns `SamsungClimateIrDiagnosticsPayload`. The infrared
  entities go into `TO_REDACT`, because their names often tell rooms, and
  nothing of the entry title or the entity ids is included. It also works on an
  entry that failed to load.

## Protocol invariants

`protocol/samsung_ac_command.py` was validated byte-for-byte against codes
captured from a physical Samsung remote (golden tests in
`tests/protocol/test_samsung_ac_command.py`, captured timing arrays in
`tests/protocol_fixtures.py`). Do **not** change the template frame, field
offsets, checksum algorithm or timing constants without new physical captures
proving the change.

## Translations

- Two locales: `en.json` and `pt-BR.json`. `tests/test_translations.py`
  parametrizes over every locale and fails if their nested key sets diverge.
- Flow strings live under `config.step.<step_id>`; abort reasons under
  `config.abort`; selector labels under `selector.<key>.options`; entity names
  under `entity.<platform>.<key>.name`; errors shown to the user under
  `exceptions.<key>.message`. Every form field has a `data_description`.

## HACS publishing requirements

[HACS](https://www.hacs.xyz/docs/publish/integration/) validates the repository
shape on every push (and HA itself runs `hassfest`). Both gates must stay
green:

- **One integration per repository**, located in `custom_components/<domain>/`.
- `manifest.json` must declare `domain`, `name`, `version`, `documentation`,
  `issue_tracker`, `codeowners`. The `version` key is **mandatory for custom
  integrations** and must parse as `AwesomeVersion` — CalVer or SemVer.
- `hacs.json` at the repo root pins the minimum HA core via the
  `homeassistant` key, always the latest release (see `CLAUDE.md`).
- Brand assets live under `custom_components/samsung_climate_ir/brand/`:
  `icon.png`, `logo.png` (+ `@2x` variants) and `icon.svg`. Home Assistant serves
  this directory directly, so there is nothing to submit elsewhere.
- `manifest.json` declares `integration_type: device`, since an entry is one air
  conditioner, and the `categories` and `connectivity` people find it by.
- A `README.md` at the repo root is required; HACS surfaces it as the
  integration description.

[Release Autopilot](https://github.com/marketplace/actions/release-autopilot) tags a release each time the
release pull request merges into `main`; HACS surfaces the five most recent
GitHub releases to users, so keep the changelog grep-able.

## Pre-commit hooks

`pre-commit` is a dev dependency (`pyproject.toml`) and
`.pre-commit-config.yaml` runs the same ruff and mypy gates as CI on every
commit.
Install once per clone:

```bash
pre-commit install
```

Skip it only on emergency `git commit --no-verify` and immediately re-run
`uv run ruff format --check .` and `uv run ruff check .`.

## Conventional commits

All commits follow [Conventional Commits](https://www.conventionalcommits.org/),
which Release Autopilot parses to bump the version and write the release notes
and `CHANGELOG.md`:

| Type | Meaning | Bump |
|---|---|---|
| `feat` | New feature | minor |
| `fix` | Bug fix | patch |
| `perf` | Performance improvement | patch |
| `deps` | Dependency bump | patch |
| `docs` | Documentation only | none |
| `refactor` | Refactor without behavior change | none |
| `test` | Test-only change | none |
| `ci` | CI / tooling change | none |
| `chore` | Anything else (rarely) | none |

- Subject line: imperative mood, lowercase, no trailing period.
- Use scopes when useful: `fix(climate): reject unconfigured hvac modes`.
- A `BREAKING CHANGE:` footer (or `!` after type) bumps the major version.

## Linting and verification

- Ruff configuration lives in `pyproject.toml` (`[tool.ruff]`) with `select = ["ALL"]`.
- Mypy configuration lives in `pyproject.toml` (`[tool.mypy]`).
- After every change run `uv run ruff format --check .`, `uv run ruff check .`,
  `uv run mypy` and `uv run pytest`. Both gates mirror CI.
- Tests live in `tests/`, mirroring the production layout. The 90 % coverage
  gate (`pyproject.toml`, `[tool.pytest.ini_options]`) prevents untested code
  from sneaking in. When a test exercises a state that is impossible under the
  new types, update or remove it — never weaken the type to satisfy the test.
