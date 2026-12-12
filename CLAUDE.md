# CLAUDE.md

Fork of [nikivanov/mural](https://github.com/nikivanov/mural) (wall-plotter firmware + web UI), being ported to run on the **MKS DLC32 MAX** controller board (ESP32-S3; https://github.com/makerbase-mks/MKS-DLC32). Remotes: `origin` = this fork, `upstream` = nikivanov/mural.

## Staying mergeable with upstream

Upstream supports two boards: `fluidnc` and `mks_dlc32` (the DLC32 **V2.1**, a different board from the MAX). This fork adds `mks_dlc32max` (+ `mks_dlc32max_bringup`) using upstream's layout. Keep it that way:
- Board facts live in one `#elif defined(MURAL_BOARD_MKS_DLC32MAX)` block in `src/board.h`, in upstream's style (constexpr pins, `MURAL_*` capability macros). Elsewhere, guard MAX-only code with those macros and keep upstream's code as the default path.
- Code reaches the SD card only through `sdcard.h` (`sdFs()`, `sdTotalBytes()`, `sdUsedBytes()`), never the `SD` global: the MAX's card is `SD_MMC`. After each upstream merge, convert any new `SD.` calls; CI's `sd-access` job fails on them.

## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature>/` in this repo. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `CONTEXT.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.
