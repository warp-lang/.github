<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="warp-logo-white.svg">
    <img src="warp-logo.svg" alt="Warp" width="260">
  </picture>
</p>

A statically typed, compiled language designed to be written mostly by AI agents working in parallel, and reviewed by humans. Not a language for building AI agents — a language for writing software with them.

## About us

Warp makes the source a canonical syntax tree with stable item IDs and one printed form, so agents' edits apply structurally, checks run per item, and diagnostics carry a stable code, exact spans, and a machine-applicable fix. Text stays the storage form, so git and editors keep working as they always have.

Start with [the design](https://github.com/warp-lang/warp/blob/main/docs/design.md).

## Projects

| Repository | What it is |
| --- | --- |
| [warp](https://github.com/warp-lang/warp) | The specification: design, syntax, corpus, decisions. |
| [warpboot](https://github.com/warp-lang/warpboot) | The Rust bootstrap compiler. |
| [warpc](https://github.com/warp-lang/warpc) | The compiler, written in Warp. |
| [.github](https://github.com/warp-lang/.github) | This profile. |

## Contributing

Every change starts as an issue and lands as its own pull request that closes it. Read the repository's `AGENTS.md` before opening either.

## Contact

Open an issue on [warp](https://github.com/warp-lang/warp/issues) to reach the people working on the language.
