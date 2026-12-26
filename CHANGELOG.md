# Changelog

## [2.0.0](https://github.com/roquerodrigo/ha-samsung-climate-ir/compare/v1.2.0...v2.0.0) (2026-12-26)

This release requires Home Assistant 2026.12.3 and keeps the air conditioner settings accurate after restarts and failed commands.

### Breaking changes

- Home Assistant 2026.12.3 or newer is now required, so update Home Assistant before installing this version. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))

### Improvements

- Downloaded diagnostics no longer include entity names or identifiers, which could reveal details about your home. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))
- The setup and reconfiguration forms now explain each field. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))
- The integration now declares its air conditioning category and infrared connectivity, making it easier to find in the Marketplace. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))

### Bug fixes

- A command that fails or times out now shows an error and keeps the previous setting, so later changes no longer turn the unit on unexpectedly. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))
- Mode, temperature, fan, swing, WindFree and panel light settings are no longer lost when Home Assistant restarts while the infrared blaster is offline. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))
- Turning the air conditioner on after a restart now returns to the last mode used, instead of the first configured one. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))
- Commands no longer fail after a restart when Home Assistant uses Fahrenheit. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))
- Climate and panel light commands given at the same time are now sent one after the other, each including the previous change. ([#58](https://github.com/roquerodrigo/ha-samsung-climate-ir/pull/58))

## [1.2.0](https://github.com/roquerodrigo/ha-samsung-climate-ir/compare/v1.1.0...v1.2.0) (2026-08-24)


### Features

* **hacs:** ship the install zip with every release ([07c0cb3](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/07c0cb389fd7bff9d01ea19bf1687a90c444ea6d))


### Development Dependencies

* **deps-dev:** bump the python-development group across 1 directory with 3 updates ([57371a9](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/57371a9810f79154136c98e4f6e8d0d79639e9b8))


### Documentation

* normalize README header layout ([eeb7afb](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/eeb7afb158b0a8c6cd66c4a0365162a17774e2bd))

## [1.1.0](https://github.com/roquerodrigo/ha-samsung-climate-ir/compare/v1.0.0...v1.1.0) (2026-08-07)


### Features

* **config_flow:** add a reconfigure step ([d618cd2](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/d618cd2ffa1a6ddbc1a3765adefb40c0a7c6631d))


### Bug Fixes

* **climate:** keep turn_on within the configured HVAC modes ([fc50dee](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/fc50dee6258dd88fa9f8eb6798ccfb279734c836))


### Development Dependencies

* **deps-dev:** bump ruff ([e1d8286](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/e1d82862e5205bfc0181361868429a58f0ad1ed3))


### Documentation

* describe the real architecture in the style guide ([089df3c](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/089df3cc93c0b4e597505d4dfdbfe8356d5622f6))


### Continuous Integration

* migrate to the shared workflows repository ([c8d4015](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/c8d4015de339780a5be1206a964d7461ac0625c3))
* run checks on pull requests targeting any branch ([01029c7](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/01029c7c0badb53b5de2572899f9177adc06f4d3))


### Miscellaneous Chores

* **deps:** let infrared-protocols follow Home Assistant core ([358b3a9](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/358b3a95c71a1a863cc00647a690234bf7e1b670))

## 1.0.0 (2026-08-06)


### Features

* default the device name to Samsung AC IR ([3aa9c29](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/3aa9c29408505bb2346bb6f6eb315e21b404c8df))
* replace placeholder brand assets with the Samsung wordmark ([c53fe1b](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/c53fe1ba1148987138fadd887ad11aa7c79fbd32))
* Samsung AC climate entity over the Home Assistant infrared domain ([eb8c703](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/eb8c7037a6c6d4007e854edf21d011f77c993746))
* switch entity to control the AC panel display ([6d95739](https://github.com/roquerodrigo/ha-samsung-climate-ir/commit/6d9573984759ff2043f95f1662fd969765b7891a))

## Changelog
