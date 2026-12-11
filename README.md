# .github

The organization-level files GitHub reads for [warp-lang](https://github.com/warp-lang). Currently that is the organization profile, which is [profile/README.md](profile/README.md) and is what the [warp-lang page](https://github.com/warp-lang) shows.

The language itself — the specification, the corpus, the toolchain contract, and the decision records — lives in [warp](https://github.com/warp-lang/warp).

The organization's assets live in `profile/` next to the profile README: `warp-logo.svg`
and `warp-logo-white.svg` (lockup), `warp-mark.svg` and `warp-mark-white.svg` (mark only),
and `warp-avatar.png` (512px, keep the mark inside the circular crop). The wordmark is set
in JetBrains Mono and shipped as outlines; its license is `profile/JetBrainsMono-OFL.txt`.

## Where each asset goes

| File | Set in |
| --- | --- |
| `profile/warp-avatar.png` (512px) | Organization settings → Profile picture. The mark sits inside GitHub's circular crop. |
| `assets/social/<repo>.png` (1280×640) | Each repository's Settings → Social preview. |
| `assets/icons/apple-touch-icon.png` (180px) | A site's `apple-touch-icon` link; it has an opaque background because iOS does not composite transparency. |
| `assets/icons/warp-512.png` | App icon or PWA `manifest` icon; `warp-512-light.png` for light backgrounds. |
| `assets/icons/favicon-16.png`, `favicon-32.png`, `favicon.svg` | Any site's `<link rel="icon">`. |
| `profile/warp-logo.svg`, `warp-logo-white.svg` | Lockups for a page header, deck, or README; the white one for dark backgrounds. |
| `profile/warp-mark.svg`, `warp-mark-white.svg` | Mark alone where the name already appears or space is square. |
