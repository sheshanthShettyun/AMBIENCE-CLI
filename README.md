# ambient

Generate ambient audio from text prompts using ACE-Step.

## Install

```bash
git clone https://github.com/sheshanthShettyun/AMBIENCE-CLI.git
cd AMBIENCE-CLI
pip install .
```

Requires [ACE-Step 1.5](https://github.com/ACE-Step/ACE-Step-1.5) cloned as a sibling directory with its own `.venv`.

```bash
cd ..
git clone https://github.com/ACE-Step/ACE-Step-1.5.git
cd ACE-Step-1.5
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && deactivate
```

## Usage

```bash
ambient                              # launch TUI
ambient generate "rainy cafe jazz"   # generate from prompt
ambient generate "misty dawn pads" -d 60 -o out.wav
ambient play output.wav              # play a WAV file
ambient list                         # view generation history
ambient library list                 # saved prompts
```

## TUI

| Key | Action |
|-----|--------|
| Tab | Switch panels |
| Up/Down | Navigate |
| Enter | Generate / Play |
| Space | Play / Pause |
| F | Favorite |
| Q | Quit |

## Stack

Python, Typer, Textual, Rich, NumPy, sounddevice, soundfile
