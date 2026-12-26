# CHANGELOG

<!-- version list -->

## v8.3.0 (2026-12-26)

### Documentation

- Add a docstring to every command and help text to every option (#47)
  ([#50](https://github.com/SteamWiz/Busy/pull/50),
  [`e6ae84e`](https://github.com/SteamWiz/Busy/commit/e6ae84ee7b574414d32cfaf6e8a3f439b63b59ef))

### Features

- Select items by ID with an id: filter (#46) ([#49](https://github.com/SteamWiz/Busy/pull/49),
  [`fb4da73`](https://github.com/SteamWiz/Busy/commit/fb4da73c44593c2b11358ee81fd60d88e364131b))


## v8.2.0 (2026-12-07)

### Bug Fixes

- Busy add fails on invalid --when (#29) ([#40](https://github.com/SteamWiz/Busy/pull/40),
  [`b7dd30c`](https://github.com/SteamWiz/Busy/commit/b7dd30c6c11032d73fe193fa98d63d6ca92d6d5c))

- Don't update timing on top item in busy add --when (#34)
  ([#43](https://github.com/SteamWiz/Busy/pull/43),
  [`ce93558`](https://github.com/SteamWiz/Busy/commit/ce93558707361a0308aad44fda6f033a03fd12a1))

- Don't update timing on unchanged top item in busy activate (#33)
  ([#42](https://github.com/SteamWiz/Busy/pull/42),
  [`33b16ea`](https://github.com/SteamWiz/Busy/commit/33b16eabd910d1e9abcaf74ef126a66217844187))

- Reject invalid plan date when editing planned items
  ([#5](https://github.com/SteamWiz/Busy/pull/5),
  [`9f603ab`](https://github.com/SteamWiz/Busy/commit/9f603abbf6dda4e653bb15181097f2c4a8294366))

- Show actual start time in dump output (#4) ([#44](https://github.com/SteamWiz/Busy/pull/44),
  [`dcb0dd3`](https://github.com/SteamWiz/Busy/commit/dcb0dd3f7b13bae193755acbb73870096aea25bd))

- Write queue files atomically so interrupted saves keep the old version (#23)
  ([#39](https://github.com/SteamWiz/Busy/pull/39),
  [`fef0363`](https://github.com/SteamWiz/Busy/commit/fef0363cede43a6a107efbb902840b9f6ee2ba19))

### Chores

- **deps**: Bump the actions group with 4 updates
  ([`aa6395c`](https://github.com/SteamWiz/Busy/commit/aa6395ca4ab222accea50e175d546a39eecf7811))

### Features

- Lock the storage directory while a command reads and writes queue files (#28)
  ([#38](https://github.com/SteamWiz/Busy/pull/38),
  [`c6e9f8c`](https://github.com/SteamWiz/Busy/commit/c6e9f8c252e14accad130c26836222faf99672f6))


## v8.1.0 (2026-10-03)

### Continuous Integration

- Name the pull-request workflow 'PR Checks'
  ([`d57eca9`](https://github.com/SteamWiz/Busy/commit/d57eca9974475bd4eb6efdc92cc71bb99611f244))

- Reference steamwiz/actions@v1
  ([`6ea339b`](https://github.com/SteamWiz/Busy/commit/6ea339be3414ba989ed10f67f1582967c12cd6ce))

- Split PR checks from release; read-only PR token, one run per PR
  ([`dffc371`](https://github.com/SteamWiz/Busy/commit/dffc371a5cd3ff9a9fed568854dd14cf5139e684))

### Features

- Add --remove-tag option to update command ([#24](https://github.com/SteamWiz/Busy/pull/24),
  [`4483238`](https://github.com/SteamWiz/Busy/commit/4483238bcaed563d7b9fb85ef29af9edc739fcaa))


## v8.0.0 (2026-10-02)

### Chores

- MIT license, copyright 2026 Francis Potter
  ([`916b014`](https://github.com/SteamWiz/Busy/commit/916b0149daf518ca6e514668dff181ae2485952d))

- Remove GitLab references
  ([`1785087`](https://github.com/SteamWiz/Busy/commit/17850879b8380399c8c8d432be0dd86906664882))

- Remove inspect-mcp dyngle operation (busy has no mcp command)
  ([`e1219bb`](https://github.com/SteamWiz/Busy/commit/e1219bbc1a4a20c39a6b5a0b3a273968f1f9716f))

### Documentation

- Drop book.toml keys rejected by mdBook 0.5 (multilingual, google-analytics)
  ([`2037214`](https://github.com/SteamWiz/Busy/commit/2037214493d1b290d3e44d552b6b18c033e1e4d7))

### Testing

- Delete uncollected 20251003 keyerror filtering test
  ([`0b3614f`](https://github.com/SteamWiz/Busy/commit/0b3614fadb484b9e1733b4b5a0f7b702d2cbe3e1))


## v7.17.0 (2026-10-01)

- Initial Release
