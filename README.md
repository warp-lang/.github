<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="profile/warp-logo-white.svg">
    <img src="profile/warp-logo.svg" alt="Warp" width="240">
  </picture>
</p>

# .github

The organization-level files GitHub reads for warp-lang: the profile page, the [Warp](https://github.com/warp-lang/warp) logo lockups, and the social and icon assets.

**Status: one generated page.** The page, the lockups, and the assets exist, and `profile/STATE.md` is generated from the other repositories by [.github/workflows/state.yml](.github/workflows/state.yml). Nothing else here is built or tested.

## Start here

| Read | What it covers |
| --- | --- |
| [profile/README.md](profile/README.md) | The organization page at github.com/warp-lang. |
| [profile/STATE.md](profile/STATE.md) | What the repositories say today: the milestones, each repository's CI, and the corpus. Generated; edit the generator, never this file. |
| [warp](https://github.com/warp-lang/warp) | The language: design, specification, examples, and test corpus. |
| [How the repositories work](https://github.com/warp-lang/warp/blob/main/docs/repositories.md) | What lives in each of the five repositories. |
| [profile/JetBrainsMono-OFL.txt](profile/JetBrainsMono-OFL.txt) | The license the wordmark's typeface ships under. |

## Where each asset goes

| File | Set in |
| --- | --- |
| `profile/warp-avatar.png`, `warp-avatar-light.png` (512px) | Organization settings → Profile picture. The mark sits inside GitHub's circular crop. |
| `assets/social/org.png`, `warp.png`, `warpboot.png`, `warpc.png` (1280×640) | Settings → Social preview, for the organization and for each repository. |
| `assets/icons/apple-touch-icon.png` (180px) | A site's `apple-touch-icon` link; it is opaque, because iOS does not composite transparency. |
| `assets/icons/icon-512.png`, `icon-512-light.png` (512px) | An app icon or a `manifest` icon; the light file for light backgrounds. |
| `assets/icons/favicon-16.png`, `favicon-32.png`, `favicon-48.png`, `favicon.svg` | A site's `<link rel="icon">`. |
| `profile/warp-logo.svg`, `warp-logo-white.svg` | A page header, deck, or README; the white one for dark backgrounds. |
| `profile/warp-mark.svg`, `warp-mark-white.svg` | The mark alone, where the name already appears or the space is square. |

The wordmark is set in JetBrains Mono and shipped as outlines.

## The state page

`profile/STATE.md` is not written by hand. [scripts/state.py](scripts/state.py) reads the roadmap in `warp`, each repository's newest CI run from the GitHub API, the corpus counts through the helpers `warp`'s own CI uses, and every `SPEC.lock`; [.github/workflows/state.yml](.github/workflows/state.yml) runs it daily at 06:17 UTC and on demand, and opens a pull request only when a fact on the page changed. Nothing is pushed to `main`.

To run it by hand, which is also how a reviewer checks a change without waiting for the schedule:

```sh
git clone https://github.com/warp-lang/.github && cd .github
git clone https://github.com/warp-lang/warp ../warp
GITHUB_TOKEN=$(gh auth token) python3 scripts/state.py --warp ../warp --out profile/STATE.md
```

It prints the page it built, and writes it only when it differs from the one on disk.

## License

No license file yet.
