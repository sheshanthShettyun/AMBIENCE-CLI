<div align="center">

```
▗▄▄▖ ▗▖  ▗▖▗▄▄▄▖▗▄▄▄▖▗▄▄▖ ▗▄▄▖▗▄▄▄▖ ▗▄▄▖
▐▛ ▜▌▐▛▚▞▜▌  █  ▐▌   ▐▛ ▜▌▐▛ ▜▌▐▌  ▐▌▐▛ ▜▌
▐▌ ▗▄▖▐▌  ▐▌  █  ▐▛▛▛ ▐▌ ▗▄▖▐▌ ▐▌▐▛▛▛ ▐▌ ▐▌
▐▚▄▟▘▐▌  ▐▌  █  ▐▌   ▐▚▄▟▘▐▌ ▐▌▐▙▄▄▖▐▚▄▟▘
▐▌ ▗▖▐▌  ▐▌▗▄█▄▖▐▙▄▄▖▐▌ ▗▖▝▚▄▞▘▐▌  ▐▌▐▌ ▗▖
▝▚▄▞▘▝▘  ▝▘▝▀▀▀▘▝▀▀▀▘▝▚▄▞▘ ▝▀▘ ▝▘  ▝▘▝▚▄▞▘
```
</div>

<br>

<table>
<tr>
<td width="55%" valign="top">

### What

**ambient** generates AI ambient music from text prompts. Type a vibe — `"misty dawn ambient pads"` — and get a WAV file. Ships with a full **Textual TUI** (lazygit-style panels) and a classic CLI for scripting.

- TUI with waveform visualization, job queue, history, and favorites
- CLI commands for `generate`, `play`, `list`, `library`
- Generation history + prompt library saved in `~/.config/prompt-ambient/`
- Real-time audio playback via `sounddevice`

### Install

```bash
# Requires Python 3.11+ and ACE-Step 1.5 as a sibling directory
git clone https://github.com/sheshanthShettyun/AMBIENCE-CLI.git
cd AMBIENCE-CLI
pip install .

# Clone ACE-Step alongside
cd .. && git clone https://github.com/ACE-Step/ACE-Step-1.5.git
cd ACE-Step-1.5 && python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && deactivate
```

### Usage

```bash
ambient                              # launch TUI
ambient generate "rainy cafe jazz"   # generate from prompt
ambient play output.wav              # play a file
ambient list                         # view history
ambient library list                 # saved prompts
```

</td>
<td width="45%" valign="top">

### Stack

<img src="https://img.shields.io/badge/Python-3776ab?style=flat-square&logo=python&logoColor=white">
<img src="https://img.shields.io/badge/Typer-0f9?style=flat-square&logo=python&logoColor=white">
<img src="https://img.shields.io/badge/Textual-0175c2?style=flat-square&logo=python&logoColor=white">
<img src="https://img.shields.io/badge/Rich-fae742?style=flat-square&logo=python&logoColor=000">
<img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white">
<img src="https://img.shields.io/badge/sounddevice-555?style=flat-square&logo=pulseaudio&logoColor=white">

### TUI Keys

| Key | Action |
|-----|--------|
| `Tab` | Switch panels |
| `Enter` | Generate / Play |
| `Space` | Play / Pause |
| `F` | Favorite |
| `Q` | Quit |

</td>
</tr>
</table>
