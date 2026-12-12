---
name: fal
description: Run any fal.ai model (image, video, audio, edit, upscale) from the shell with fal-gen. Use when Brooklyn asks for fal, imagegen or videogen through fal, a fal model by name, or a model only fal hosts. Keep Flora work in Flora and BFL work in bfl-cli unless she asks to switch.
---

# fal-gen

`fal-gen` (this folder, linked into `~/.local/bin`) is a uv inline-script over the
maintained `fal-client` package: it submits to the queue, streams logs, uploads local
files and downloads every output. No install step; uv caches the deps.

Auth is `FAL_KEY` from chezmoi `dot_zsh.d/40-secrets.zsh`. Never print it. `fal-gen price`
is the free auth check.

```sh
fal-gen search flux 2                     # find endpoints
fal-gen price fal-ai/flux-2-pro           # USD per unit; quote it before a paid batch
fal-gen run fal-ai/flux-2-pro -p "..." image_size=landscape_16_9 -o ./out
fal-gen run fal-ai/flux-2-pro/edit -p "..." image_urls='["./ref.png"]' -o ./out
fal-gen run fal-ai/kling-video/v2.1/pro/image-to-video -p "..." image_url=./still.png duration=5
fal-gen get <endpoint> <request_id> -o ./out   # recover; never resubmit
```

- `k=v` values parse as JSON when they can. Any value naming a local file is uploaded,
  including inside JSON lists and objects. `--json '{...}'` takes a whole body.
- `--dry-run` prints the final arguments without spending.
- Each run writes `<endpoint>-<id>.json` (arguments, seconds, result) beside its files.
- Read an endpoint's input schema at `https://fal.ai/models/<endpoint>/api` before
  guessing argument names.
- Quote dollars from `fal-gen price` before batches; look at each result before
  paying for variants.
