# CLAUDE.md

Guidance for Claude Code (claude.ai/code) agents working in this repository.

## Always read `CODE_STYLE.md` first

Before creating, renaming or restructuring any file/class/function, **read
[`CODE_STYLE.md`](./CODE_STYLE.md)**. It is the single source of truth for
conventions: language, file organisation, naming, typing, properties vs
`__init__`, imports, docstrings, comments, translations, lint workflow.

## Verification workflow

**After every code change, always run lint then tests, in that order, before
declaring the task done:**

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
```

## Architecture

This integration has **no API client, no coordinator, no polling and no
authentication**. It is a consumer of Home Assistant's native `infrared`
domain. Per-file responsibilities are documented in
`CODE_STYLE.md`. `infrared_protocols` (which `SamsungAcCommand` extends)
already ships with HA core as a dependency of the `infrared` component, so
the manifest declares no `requirements`.

### One state, one owner

Every frame carries the *entire* state of the unit, display included: the
Samsung protocol has no incremental commands. So the climate entity and the
display switch share one frozen `SamsungClimateIrUnitState`, owned by the
`SamsungClimateIrUnitController` on `entry.runtime_data`:

- `async_change` takes a function from state to state, sends the frame of the
  result and only then assumes it. A failed send leaves the state alone, and the
  base entity turns it into a translated `HomeAssistantError`.
- Its lock covers both entities. `PARALLEL_UPDATES` is per platform, so it does
  not stop a climate command and the switch from overlapping. A change is a
  function so that it applies to what the previous command left.
- While the unit is off, only a change of the HVAC mode is sent. Everything else
  is kept, and goes out with the frame that turns the unit on.
- A send that is cancelled, by a script that stops for example, assumes the new
  state: nobody knows whether the frame left, and it most likely did.
- `async_hear` takes the frames of the remote without the lock. During a send, a
  frame equal to the one being sent is the echo of the emitter. A different one is
  somebody using the remote, most likely after ours, so it stays when the send
  ends.
- `mode` is the last mode the unit was on in, never "off": the power-off frame
  carries one, and turning on returns to it. It starts at the first configured
  mode, and both the commands and the receiver refuse the ones left out.

### What is stored across restarts

The state string is `unavailable` while the emitter is offline, so each entity
stores its part in `extra_restore_state_data`: `unit/stored_climate.py` and
`RestoreClimate` for the climate entity, the display for the switch. Without that
data, the last state and its attributes are read instead. The stored modes use
the names of the attributes, so one function reads both.

### Protocol invariants (validated against a physical remote)

`protocol/samsung_ac_command.py` was validated byte-for-byte against codes
captured from the real remote (see the golden tests in
`tests/protocol/test_samsung_ac_command.py`, including full captured timing
arrays in `tests/protocol_fixtures.py`). Do **not** change the template frame,
field offsets, checksum algorithm or timing constants without new physical
captures proving the change. Power lives at byte 6 bits 7-6 **and** byte 13
bits 5-4 (both copies must agree when decoding).

### WindFree/turbo interplay

WindFree (preset) forces fan auto + swing off; picking a non-auto fan or swing
on drops the preset; heat/fan-only modes drop it too. Fan "turbo" rides with
`SamsungAcFanSpecial.POWERFUL`. These rules mirror how the physical remote behaves and
live in `unit/transitions.py`.

## Tests

`tests/` mirrors the production layout. Nothing of the `infrared` component is
mocked: `infrared_blaster` in `tests/conftest.py` sets it up with an `Emitter`
that records what it is asked to send, checks every timing, and can fail, go
offline or hold a send, and a `Receiver` that plays any signal.

`tests/test_compatibility.py` is the contract with existing installations, with
the exact frame of each action. A change that breaks it needs a migration, or a
physical capture that proves the frame wrong.

## Home Assistant version

The repository always runs on the **latest stable** Home Assistant. Check PyPI
and bump before any other change. The version is written in three places that
must be equal, and `tests/test_versions.py` fails when they are not:

1. `pyproject.toml` `[dependency-groups] dev`: `homeassistant==<X.Y.Z>`.
2. The same group: `pytest-homeassistant[bluetooth]==<X.Y.Z>`. Home Assistant
   publishes the harness with its own version number. The `bluetooth` extra
   pins `habluetooth`, which the harness patches: without it, a new lock
   resolves an incompatible release and every test fails.
3. `hacs.json`: `"homeassistant": "<X.Y.Z>"`, the minimum HACS enforces.

The same test checks a fourth pin: `infrared-protocols`, in the `dev` group, is
the exact version in the manifest of the `infrared` component of that Home
Assistant. Dependabot ignores it for that reason.

`pytest` and `pytest-asyncio` are not pinned directly, because the harness pins
them; `pytest-cov` is, because it does not.
