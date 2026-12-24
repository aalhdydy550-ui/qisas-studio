<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
# Getting Started — From Install to Your First Video

New-user guide for **qisas-studio**: a studio that produces short Arabic
story videos (Facebook + YouTube Shorts) with one command. Arabic version:
[`getting-started.md`](getting-started.md).

> **Expected time:** ~15 minutes after the downloads finish; the
> first install downloads ~1 GB (see the download list in §1 below).
> **Cost:** $0 on the free path — no keys, no credits.

## 1) What is this project?

`studio` is one orchestration layer that unifies three tools installed on
your machine:

| Layer | Tool | Role |
|---|---|---|
| Intelligence | OmniRoute | Hook, title, and caption via free models |
| Production | OpenMontage | Script, narration, images, assembly |
| Assembly | Concat | Editable project + video export |

Result: a vertical **720×1280** video, **50–60 seconds** long, Arabic
narration in a male voice (Piper), with on-screen writing synced to the
speech **below the picture only**.

### Up-front downloads (first install)

Before that clock starts, setup downloads these files once (needs
internet — the demo itself needs no internet once setup is done):

| Download | Approximate size |
|---|---|
| Heavy Python packages: whisper (~478 MB) and moviepy (~269 MB) — lazy, not installed up front unless you pass `--with`/`--full` | ~747 MB when installed |
| Shared environment `.venv-youtube` (gTTS + YouTube API + auto-cut) | ~163 MB |
| Piper voice model (ar_JO-kareem-medium) from HuggingFace: <https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx> (plus its `ar_JO-kareem-medium.onnx.json` config file beside it) | 63 MB |
| apt packages (ffmpeg, an Arabic font, and others) + fonts | depends on your system |

**First-install total: roughly 1 GB.**

## 2) Requirements

- **Linux (Ubuntu)** — on Windows use WSL2 + Ubuntu (the supported way).
  On macOS it generally works, but the auto-restore layer is Linux-only.
- Python 3 and ffmpeg (the installer checks them and prints an honest
  PASS/FAIL per check).
- Node.js 22+ and npm — needed only to install OmniRoute
  (`npm install -g omniroute`) in §3; without them the installer
  skips the server step with an explicit warning.
- No API key is needed to start: the free path works with no keys.

## 3) Install

```bash
# From the studio folder:
bash setup.sh
```

The installer checks everything — tools, models, fonts, logo, server —
and creates `config.yaml` from `config.example.yaml` if missing. It is
safe to re-run at any time.

Do not run `setup-env.sh` — it is for restoring the owner's VM only;
the installer is `setup.sh`.

Then check status only (no repairs):

```bash
python3 studio.py doctor
```

The essential checks should pass; optional warnings (tools or accounts
you have not set up yet) do not necessarily block the demo. Do not
expect a fixed perfect score on a fresh install. If an essential check
fails, read its message — it tells you exactly what is missing and how
to fix it.

### Installing the three tools

`bash setup.sh` alone does not install the three tools — install them
yourself with these literal commands before your first demo:

**1) OmniRoute** (intelligence — hook, title, caption):

```bash
npm install -g omniroute
omniroute serve --no-open --daemon --port 20128
```

Repository: <https://github.com/ChrisCompton/omniroute>

**2) OpenMontage** (production — script, narration, images, assembly):

```bash
git clone https://github.com/OpenMontageInc/OpenMontage.git
cd OpenMontage
make setup
```

Requirements: Python 3.10+, FFmpeg, Node.js 22.x, 24.x, or 26.x.
Repository (AGPL-3.0): <https://github.com/OpenMontageInc/OpenMontage>

Alternative without `make`:

```bash
git clone https://github.com/OpenMontageInc/OpenMontage.git
cd OpenMontage
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd remotion-composer && npm install && cd ..
pip install piper-tts
cp .env.example .env
```

**3) Concat** (assembly — editable project + video export),
version v0.2.14 (the current local version since 2026-12-14,
with MCP negotiation and its 12 expected tools verified;
note: the project format changed irreversibly in 0.2.13, so
back up old projects before opening them with the new version):

```bash
curl -L -o Concat-0.2.14-x86_64.AppImage \
  https://github.com/jub0t/Concat/releases/download/v0.2.14/Concat-0.2.14-x86_64.AppImage
# Verify the checksum — it must be
# 962a36402351b4d8c2d87f280094ec28628c184ccf36810fefb08138f34e26e8
sha256sum Concat-0.2.14-x86_64.AppImage
chmod +x Concat-0.2.14-x86_64.AppImage
./Concat-0.2.14-x86_64.AppImage --appimage-extract
# The binary is then at: squashfs-root/usr/bin/concat
```

Repository: <https://github.com/jub0t/Concat>

**Note on `headless-editor`:** the `headless-editor` (the demo's
default backend) is a private, owner-only core with no public
repository — do not clone anything. If you do not have it, use an
alternative backend with `run`: `--backend mlt` or
`--backend concat`.

## 4) Your first video — the built-in demo

Before the command: the studio will ask you once for your GitHub
username to confirm you starred the `aalhdydy550-ui/qisas-studio`
repository (★) — one step, and you can skip it for now if you have no
account (the run proceeds and the question comes back on the next
online run).

```bash
python3 studio.py --noncommercial run --demo
```

`--noncommercial` declares your use non-commercial, which prevents
the 30-day commercial trial clock — started by the first run without
this flag — from starting.

This builds a real vertical 720×1280 video in ~1 minute on the free path
only (Piper + generated backgrounds + logo) — no keys, no credits. The
demo itself needs no internet once setup is done. Find the output file
in the folder the command prints (under `runs/` or the path you gave).

Verify the video:

```bash
python3 studio.py check --video <path-to-video>
```

## 5) Your first video from a real story

Ready-made example — the built-in demo story "He sold his cow and
shared the seeds" (`demo/meta.json` + `demo/story.txt` in the repo):

```bash
python3 studio.py --noncommercial run --demo --out runs/demo-first.mp4
```

This exact command was verified live: it creates the output folder
if missing (even a nested folder that does not exist yet).

> Note: `run --story/--project` needs a ready OpenMontage project
> (such as `anza-part1`, which exists only on the owner's machine
> and no new user has) — so always start with the built-in demo
> above until you have your own project ready (see "Installing the
> three tools" in §3).

Every run creates a folder in `runs/<story>-<time>/` containing:
`script-ai.json` (hook and caption), `manifest.json` (assets),
`assets/` (images + narration + writing), and `run-log.json`
(steps and timings).

> Note on `--dry-run`: it works with `--demo` — it prints the plan
> (the effective backend, mlt, and the steps) with no rendering and
> no files (verified live: ~0.4 seconds). With
> `run --story/--project` it prints what the run would do without
> calling any layer.

## 6) Thumbnail

```bash
python3 studio.py thumbnail --video runs/demo-first.mp4 \
    --hook "She threw me out at midnight… and a year later she kissed my hand!"
```

## 7) Publishing — try it first without publishing anything

```bash
python3 studio.py publish --video runs/demo-first.mp4 \
    --title "He sold his cow and shared the seeds | Short story" --dry-run
```

`--dry-run` shows the exact payload before anything goes live. Real
publishing: Facebook works directly via the connected `facebook-cli`;
YouTube needs a one-time OAuth setup — see
[`README-AR.md`](../README-AR.md), section «النشر على يوتيوب»
(Arabic), or ask in an issue.

## 8) The daily line — queue and batches

The default queue file is `runs/queue.md` (from
`config.example.yaml`). If your `config.yaml` is older and
`paths.queue_file` is empty, set it to `"runs/queue.md"` before your
first story.

Add a story to the queue in one line (ready-made example — the
built-in demo story's own text):

```bash
python3 studio.py queue add --title "He sold his cow and shared the seeds" --text-file demo/story.txt
```

Print today's plan with no spend:

```bash
python3 studio.py daily --dry-run
```

A batch (dry-run by default, prints the plan; real run only with
`--execute`):

```bash
python3 studio.py batch --count 3 --source openmontage
```

## 9) Commands you will use every day

| Command | What it does |
|---|---|
| `python3 studio.py status` | Server and binaries status |
| `python3 studio.py doctor` | 40 system checks |
| `python3 studio.py doctor --llm` | Status of the five LLM legs |
| `python3 studio.py llm-status` | The legs in order, with the date |
| `python3 studio.py version` | Version and remote status |
| `python3 studio.py help-ar` | Arabic help for every command |
| `python3 studio.py analyze --dna --video <file>` | Viral-DNA analysis of a video |
| `python3 studio.py scene-plan --story 4` | Scene plan before spending any credits |
| `python3 studio.py balance --cap 600` | Veo spend cap |

### Discovering commands — a map of the 212 commands
Current version: **0.2.1**.
Automated tests green: **7863**.

The tool has 212 commands; these three reveal the map:

| Command | What it does |
|---|---|
| `python3 studio.py groups list` | Lists the four groups (video, growth, reliability, team) and each group's commands |
| `python3 studio.py contract` | Reveals the project contract: schema, core commands, and check status |
| `python3 studio.py capabilities list` | Lists every capability and its limits (supported / partial / not supported) and the command behind each |

## 10) Golden rules for new users

1. **Never put keys in config files.** An OmniRoute gateway key (if any)
   goes through the `OMNIROUTE_API_KEY` environment variable only.
2. **Try `--dry-run` before any real run** — especially `publish`,
   `batch`, and `daily`.
3. **On-screen writing goes below only** — never any text at the top;
   the narrator is always a man; the vertical video is 50–60 seconds.
4. **Do not touch the real queue or published videos in your
   experiments** — test data only.
5. Before any upload to GitHub, verify:
   `git check-ignore client_secrets.json youtube-token.json config.yaml .env` (YouTube secrets live outside the tree in `~/.config/qisas-studio/` — never put them inside it)
   — all of them must show as ignored.

## 11) Troubleshooting

| Problem | Fix |
|---|---|
| "omniroute command not found in PATH" | `npm install -g omniroute`, then `omniroute serve --no-open --daemon --port 20128` |
| "Server is not responding" | Start the server with the command above; verify with `python3 studio.py status`; stop it afterwards with `omniroute stop` |
| "No run with this ID" | Run `produce` first (or a full `run`) before `assemble` |
| Tight memory | Export needs the machine idle; do not run an APK build or another render in parallel |

## 12) Where to go next

- Full reference: [`README-AR.md`](../README-AR.md) (Arabic) and
  [`README.md`](../README.md) (English gateway)
- Change log: [`CHANGELOG.md`](../CHANGELOG.md)
- Example commands and expected output: [`examples/`](../examples/)
- Want to contribute? [`CONTRIBUTING.md`](../CONTRIBUTING.md)
- Found a security issue? [`SECURITY.md`](../SECURITY.md) — report it
  privately, never in a public issue.
- A question? Open an issue from the "Question" template
  (`.github/ISSUE_TEMPLATE/question.md`).
