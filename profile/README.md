<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="warp-logo-white.svg">
    <img src="warp-logo.svg" alt="Warp" width="240">
  </picture>
</p>

# warp-lang

Warp is a statically typed, compiled language designed to be written mostly by AI agents working in parallel, and reviewed by humans.

**Status: design stage.** The specification is written and [`warpboot`](https://github.com/warp-lang/warpboot) parses and prints Warp; no compiler checks or runs a program yet.

[![Stars across the organization's repositories](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fwarp-lang%2F.github%2Fmain%2Fprofile%2Fbadges%2Fstars.json)](https://github.com/orgs/warp-lang/repositories)

## State

[State of Warp](STATE.md): every roadmap milestone and where it stands, the newest CI run in each repository, and the size of the corpus. It is generated from the repositories rather than written by hand, and it names the day its facts were read.

## Hello, world

The whole program, in [`hello-world`](https://github.com/warp-lang/hello-world):

```warp
module main

// Greets the world, and says so when the write fails.
fn main(args: &List<String>) -> Int effect {io} {
    let line = "hello, world\n"
    let bytes = std::bytes_of(&line)
    match std::stdout_write(&bytes) {
        IoError => 1
        _ => 0
    }
}
```

Today the toolchain parses it and stops there: `warpboot check` reports no diagnostics, and nothing yet checks or runs a program ([roadmap](https://github.com/warp-lang/warp/blob/main/docs/roadmap.md)).

## Start here

| Read | What it covers |
| --- | --- |
| [The design](https://github.com/warp-lang/warp/blob/main/docs/design.md) | The claim Warp makes, the guarantees behind it, and what each one costs. |
| [The syntax](https://github.com/warp-lang/warp/blob/main/docs/syntax.md) | The rules and the surface in one screen. |
| [The roadmap](https://github.com/warp-lang/warp/blob/main/docs/roadmap.md) | What is specified, what is built, and what comes next. |
| [The toolchain contract](https://github.com/warp-lang/warp/blob/main/docs/toolchain-api.md) | The interface an editor, a checker, and a compiler speak. |
| [How the repositories work](https://github.com/warp-lang/warp/blob/main/docs/repositories.md) | How one change becomes one issue, one pull request, and one merge. |
| [AGENTS.md](https://github.com/warp-lang/warp/blob/main/AGENTS.md) | The rules a change follows; open an issue on `warp` to ask a question. |

## Projects

| Repository | What it is |
| --- | --- |
| [`warp`](https://github.com/warp-lang/warp) | The specification: design, syntax, corpus, and decisions. |
| [`warpboot`](https://github.com/warp-lang/warpboot) | The bootstrap compiler, in Rust. |
| [`warpc`](https://github.com/warp-lang/warpc) | The compiler, in Warp. |
| [`agent-benchmarks`](https://github.com/warp-lang/agent-benchmarks) | How agents implement one problem in each language. |
| [`.github`](https://github.com/warp-lang/.github) | This page and the organization's assets. |

## License

[`warp`](https://github.com/warp-lang/warp), [`warpboot`](https://github.com/warp-lang/warpboot), and [`warpc`](https://github.com/warp-lang/warpc) are MIT; each carries its license in its own `LICENSE` file. [`agent-benchmarks`](https://github.com/warp-lang/agent-benchmarks), [`hello-world`](https://github.com/warp-lang/hello-world), and this page's own repository, [`.github`](https://github.com/warp-lang/.github), have no license file yet.
