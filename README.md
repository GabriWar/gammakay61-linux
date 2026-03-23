# gammakay61-linux

Linux RGB controller for the Gammakay61 (SK61L) mechanical keyboard. Reverse-engineered USB HID protocol — no Windows software needed.

## Features

- **12 built-in effects** with custom colors (ripple, wave, breath, starlight, etc.)
- **Static color** mode (single RGB color for all keys)
- **Per-key RGB** — set individual key colors stored on the keyboard
- **Live animations** — PC-driven effects at 40fps (rainbow spiral, plasma, fire, ocean, etc.)
- **Custom animations** — write your own effects in Python
- **Macros** — store key sequences on the keyboard (FN+key triggers)
- **Key remapping** — remap any key on normal or FN layer
- **Polling rate** — always set to 1000Hz
- **Factory reset** — recover from any bad state

## Requirements

- Python 3
- `python-hidapi` (`sudo pacman -S python-hidapi` or `pip install hidapi`)
- USB permissions (see Setup below)

## Setup

### USB Permissions

Create a udev rule so you don't need root:

```bash
sudo tee /etc/udev/rules.d/99-gammakay61.rules > /dev/null <<'EOF'
SUBSYSTEMS=="usb", ATTRS{idVendor}=="1ea7", ATTRS{idProduct}=="9018", MODE="0666"
KERNEL=="hidraw*", ATTRS{idVendor}=="1ea7", MODE="0666"
EOF
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Replug the keyboard after creating the rule.

## Usage

### Effects

```bash
# Built-in effects
./gammakay.py effect ripple
./gammakay.py effect ripple --color1 0,0,255 --color2 255,0,0 --speed 10
./gammakay.py effect wave --speed 20 --brightness 100
./gammakay.py effect starlight --color1 255,255,255 --speed 50
./gammakay.py effect cycle
./gammakay.py effect breath --color1 255,0,0 --color2 0,0,255

# Static color
./gammakay.py color 148 0 211           # Purple
./gammakay.py color 255 0 0             # Red
./gammakay.py color 0 255 255 50        # Cyan at 50% brightness
```

Available effects: `wave`, `breath`, `cycle`, `starlight`, `encounter`, `rain`, `pulse`, `cross`, `trigger`, `ripple`, `blossom`, `static`

Speed: lower = faster (effect-dependent ranges, typically 1-110)

### Per-Key RGB

Colors are stored on the keyboard — no software needed after setting.

```bash
# Built-in presets
./gammakay.py perkey gaming        # WASD red, space blue, esc orange, rest purple
./gammakay.py perkey vim           # HJKL green, esc red, i yellow
./gammakay.py perkey rainbow       # Each row a different color
./gammakay.py perkey off           # All LEDs off

# Custom from JSON file
./gammakay.py perkey custom my_colors.json
```

Custom JSON format:
```json
{
  "default": [50, 0, 80],
  "w": [255, 0, 0],
  "a": [255, 0, 0],
  "s": [255, 0, 0],
  "d": [255, 0, 0],
  "space": [0, 100, 255],
  "enter": [0, 255, 0]
}
```

Key names: `esc`, `n1`-`n0`, `minus`, `plus`, `bksp`, `tab`, `q`-`p`, `lqu`, `rqu`, `k29`, `caps`, `a`-`l`, `sem`, `quo`, `enter`, `lshift`, `z`-`m`, `comma`, `dot`, `qmark`, `rshift`, `lctrl`, `win`, `lalt`, `space`, `ralt`, `book`, `rctrl`, `fn`

### Live Animations

PC-driven effects that run continuously. Ctrl+C to stop.

```bash
# Built-in animations
./gammakay.py live hypno           # Hypnotic rainbow spiral
./gammakay.py live plasma          # Psychedelic plasma waves
./gammakay.py live fire            # Fire effect
./gammakay.py live ocean           # Ocean waves
./gammakay.py live rainbow_wave    # Classic rainbow wave
./gammakay.py live breathing_rows  # Per-row breathing
./gammakay.py live pulse           # Purple pulse

# Custom animation from Python file
./gammakay.py live my_effect.py
```

#### Custom Animation Format

Create a `.py` file with a `color(t, col, row)` function:

```python
# t = frame counter (~40fps), col = 0-13, row = 0-4
# Available: sin, cos, sqrt, math, hsv(hue, sat, val) -> (r,g,b)

def color(t, col, row):
    hue = (t * 3 + col * 25 + row * 40) % 360
    return hsv(hue, 1.0, 1.0)
```

See the `examples/` folder for more.

### Macros

Store key sequences on the keyboard. Triggered by FN+key.

```bash
# FN+G types "claude"
./gammakay.py macro g "claude" --delay 50

# FN+G types "claude" with per-letter timing
./gammakay.py macro g "claude" --pauses 20,500,50,300,50,1500,50

# FN+ESC sends Ctrl+Shift+T (reopen tab)
./gammakay.py macro esc "ctrl+shift+t"

# FN+1 types "gg" 3 times
./gammakay.py macro n1 "gg" --repeat 3

# Replace CAPS with ESC on normal layer (no FN needed)
./gammakay.py macro caps esc --normal
```

Macro limits: ~42 key press+release pairs, minimum 20ms delay, up to 65535 repeats.

### Key Remapping

```bash
./gammakay.py remap caps esc           # Caps Lock -> Escape
./gammakay.py remap caps esc --fn      # FN+Caps -> Escape
```

### Utilities

```bash
./gammakay.py info     # Show current keyboard settings
./gammakay.py reset    # Factory reset (fixes everything)
```

## Protocol

See [PROTOCOL.md](PROTOCOL.md) for the full reverse-engineered USB HID protocol documentation.

## Device Info

| Field | Value |
|-------|-------|
| Keyboard | Gammakay61 / GamaKay MK61 |
| USB ID | `1ea7:9018` (SHARKOON SK61L) |
| MCU | WB32F3 (ARM Cortex-M) |
| HID Interface | `usage_page=0xFF01`, `usage=0x01` |
| Keys | 61 keys, 70-position LED matrix |

## Known Limitations

- **Blossom effect** ignores custom colors (always rainbow)
- **Mouse buttons** via remap don't work (OS sees keyboard, not mouse)
- **Stored animations** don't auto-cycle — use `live` mode for animations
- **Per-key custom colors** require factory reset before writing new data
- **Starlight** changes color behavior with speed values
- Speed 0 or max values may turn some effects off

## License

MIT
