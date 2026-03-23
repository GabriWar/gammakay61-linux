# gammakay61-linux

Reverse-engineered Linux controller for the **Gammakay61 / GamaKay MK61** (SK61L) mechanical keyboard. Full RGB control, macros, key remapping, and custom animations — no Windows software needed.

The USB HID protocol was reverse-engineered by extracting and analyzing the JavaScript source from the official Electron-based Windows configurator.

## What Can It Do?

| Feature | Stored on Keyboard | Needs PC Running |
|---------|:-:|:-:|
| Built-in effects (ripple, wave, etc.) | Yes | No |
| Custom effect colors | Yes | No |
| Static single color | Yes | No |
| Per-key RGB colors | Yes | No |
| Key remapping | Yes | No |
| Macros (FN+key) | Yes | No |
| Live animations (rainbow spiral, plasma, etc.) | No | Yes |
| Custom Python animations | No | Yes |

## Quick Start

```bash
# Install dependency
sudo pacman -S python-hidapi   # Arch/Manjaro
# or: pip install hidapi

# Set up USB permissions (one time)
sudo tee /etc/udev/rules.d/99-gammakay61.rules > /dev/null <<'EOF'
SUBSYSTEMS=="usb", ATTRS{idVendor}=="1ea7", ATTRS{idProduct}=="9018", MODE="0666"
KERNEL=="hidraw*", ATTRS{idVendor}=="1ea7", MODE="0666"
EOF
sudo udevadm control --reload-rules && sudo udevadm trigger

# Replug keyboard, then:
chmod +x gammakay.py
./gammakay.py effect ripple --color1 0,0,255 --color2 255,0,0 --speed 10
```

## Effects

12 built-in effects with customizable colors, speed, and brightness. Stored on keyboard firmware — works without the PC after setting.

```bash
./gammakay.py effect ripple --color1 0,0,255 --color2 255,0,0 --speed 10
./gammakay.py effect wave --speed 20
./gammakay.py effect starlight --color1 255,255,255 --speed 50
./gammakay.py effect breath --color1 255,0,0 --color2 0,0,255
./gammakay.py effect cycle --brightness 100
./gammakay.py effect cross --color1 255,255,255 --color2 0,255,0
```

| Effect | ID | Custom Colors | Notes |
|--------|----|:---:|-------|
| wave | 0 | 8 colors | Rainbow gradient |
| breath | 1 | 2 colors | Alternating breathe |
| cycle | 2 | — | Full rainbow cycle |
| starlight | 3 | 1 color | Default blue, needs explicit color |
| encounter | 4 | 2 colors | |
| rain | 5 | 1 color | |
| pulse | 6 | 2 colors | |
| cross | 7 | 2 colors | |
| trigger | 8 | 2 colors | |
| ripple | 9 | 2 colors | Reactive, triggers on keypress |
| blossom | 10 | — | Ignores custom colors |
| static | 12 | 1 color | Solid color |

**Speed:** lower value = faster. Range varies per effect (typically 1-110).

**Brightness:** 0-100.

### Static Color Shorthand

```bash
./gammakay.py color 148 0 211       # Purple
./gammakay.py color 255 0 0         # Red
./gammakay.py color 0 255 255 50    # Cyan at 50% brightness
```

## Per-Key RGB

Set individual key colors. Stored on keyboard firmware.

```bash
./gammakay.py perkey gaming         # WASD red, space blue, esc orange
./gammakay.py perkey vim            # HJKL green, esc red, i yellow
./gammakay.py perkey rainbow        # Each row a different color
./gammakay.py perkey off            # All LEDs off
./gammakay.py perkey custom colors.json
```

### Custom JSON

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

<details>
<summary>All key names</summary>

`esc` `n1` `n2` `n3` `n4` `n5` `n6` `n7` `n8` `n9` `n0` `minus` `plus` `bksp` `tab` `q` `w` `e` `r` `t` `y` `u` `i` `o` `p` `lqu` `rqu` `k29` `caps` `a` `s` `d` `f` `g` `h` `j` `k` `l` `sem` `quo` `enter` `lshift` `z` `x` `c` `v` `b` `n` `m` `comma` `dot` `qmark` `rshift` `lctrl` `win` `lalt` `space` `ralt` `book` `rctrl` `fn`

</details>

## Live Animations

PC-driven effects rendered at ~40fps. Ctrl+C to stop — keyboard falls back to its stored effect.

```bash
./gammakay.py live hypno            # Hypnotic rainbow spiral
./gammakay.py live plasma           # Psychedelic plasma waves
./gammakay.py live fire             # Fire (red/orange/yellow)
./gammakay.py live ocean            # Ocean waves (cyan/blue)
./gammakay.py live rainbow_wave     # Classic rainbow
./gammakay.py live breathing_rows   # Per-row color breathing
./gammakay.py live pulse            # Purple pulse
```

### Custom Animations

Write a Python file with a `color(t, col, row)` function and pass it to `live`:

```bash
./gammakay.py live my_effect.py
```

```python
# my_effect.py
# t = frame counter (~40fps), col = 0-13, row = 0-4
# Available: sin, cos, sqrt, math, hsv(hue, sat, val) -> (r,g,b)

def color(t, col, row):
    hue = (t * 3 + col * 25 + row * 40) % 360
    return hsv(hue, 1.0, 1.0)
```

See `examples/` for more: matrix rain, lava lamp, etc.

## Macros

Store key sequences on the keyboard. Triggered by FN+key — works without PC.

```bash
# FN+G types "claude"
./gammakay.py macro g "claude" --delay 50

# FN+H types "gabriel" with dramatic timing
./gammakay.py macro h "gabriel" --pauses 20,500,50,300,50,1500,50

# FN+ESC reopens closed browser tab
./gammakay.py macro esc "ctrl+shift+t"

# FN+CAPS = Alt+Tab
./gammakay.py macro caps "alt+tab"

# FN+1 spams "gg" three times
./gammakay.py macro n1 "gg" --repeat 3

# Copy-paste combo on FN+2
./gammakay.py macro n2 "ctrl+c,ctrl+v"
```

**Limits:** ~42 key press+release pairs per macro, 20ms minimum delay, up to 65535 repeats.

### Timing Options

| Flag | Description | Example |
|------|-------------|---------|
| `--delay MS` | Uniform gap between letters | `--delay 100` |
| `--pauses D1,D2,...` | Per-letter pause before each keypress | `--pauses 20,500,50,300` |
| `--delays D1,D2,...` | Raw per-action timing (down,up,down,up,...) | `--delays 20,20,500,20` |
| `--repeat N` | Repeat entire macro N times | `--repeat 5` |
| `--normal` | Bind to normal layer instead of FN | replaces the key |

## Key Remapping

Remap any key on the normal or FN layer. Stored on keyboard.

```bash
./gammakay.py remap caps esc          # Caps Lock becomes Escape
./gammakay.py remap caps esc --fn     # FN+Caps becomes Escape
```

## Utilities

```bash
./gammakay.py info                    # Show current settings
./gammakay.py reset                   # Factory reset (the panic button)
```

## How It Works

The Gammakay61 uses a **WB32F3** ARM Cortex-M microcontroller with a USB HID interface for configuration. The Windows software is an Electron app — the JavaScript source was extracted from `app.asar` and analyzed to reverse-engineer the protocol.

Communication uses **HID Feature Reports** (report ID `0x07`, 264 bytes) on a vendor-specific interface (`usage_page=0xFF01`).

Key commands:
- `0x01` — Set profile / factory reset
- `0x02` — Write device settings (effect, brightness, speed, colors)
- `0x03` — Write key matrix (remapping)
- `0x05` — Write macro data
- `0x06` — Enable EP2
- `0x07` — Live LED data (per-key RGB, temporary)
- `0x08/09/0a` — Store custom LED color/frame/effect data
- `0x82` — Read device settings

See [PROTOCOL.md](PROTOCOL.md) for the complete protocol specification.

## Device Compatibility

Tested with:
- **Gammakay61 / GamaKay MK61** (USB ID `1ea7:9018`, reported as "SHARKOON SK61L")

May work with other keyboards using the same WB32F3 controller and MK Series software (MK68, GK8150, etc.) — PRs welcome.

## Known Limitations

- **Blossom** ignores custom colors (firmware always uses rainbow)
- **Mouse buttons** via remap don't work (OS identifies device as keyboard only)
- **Stored custom per-key colors** require factory reset before writing new data
- **Live animations** need the PC running continuously
- **Only one macro/remap** operation at a time resets the full key matrix to defaults

## License

MIT
