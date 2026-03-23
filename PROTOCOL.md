# Gammakay61 (SK61L) RGB Protocol - Reverse Engineered

## Device Info

| Field | Value |
|-------|-------|
| Vendor ID | `0x1EA7` (SHARKOON) |
| Product ID | `0x9018` (SK61L) |
| Microcontroller | WB32F3 (ARM Cortex-M) |
| HID Interface | `usage_page=0xFF01`, `usage=0x01` |
| Report ID | `0x07` |
| Report Size | 264 bytes (1 byte report ID + 263 bytes data) |
| Keys | 61 keys, 70-position LED matrix (14 cols × 5 rows) |
| hidraw device | Typically `/dev/hidraw5` (interface 2) |

## Command Format

All commands use HID Feature Reports (Linux: `HIDIOCSFEATURE` ioctl).

```
Byte 0   = 0x07        (Report ID, always 0x07)
Byte 1   = Command ID
Byte 2   = Profile ID  (0x01-0x04, or 0xFF for reset)
Byte 3+  = Command-specific data
```

## Commands

### 0x01 - SetProfile / Factory Reset

```
Data[0] = 0x07
Data[1] = 0x01
Data[2] = Profile ID (0x01-0x04) or 0xFF for factory reset
```

- `Data[2] = 0xFF` → Factory reset (wait 2000ms after sending)
- `Data[2] = 0x01` → Switch to profile 1

### 0x02 - Write Device Settings

Read-modify-write approach:
1. Send `0x82` to read current settings
2. Copy response with shift: `Data[8+i] = response[8+i-1]`
3. Modify specific bytes
4. Send with command `0x02`

```
Data[0]     = 0x07
Data[1]     = 0x02
Data[2]     = 0x01          (Profile 1)
Data[8+0]   = Polling rate  (1=125Hz, 2=250Hz, 3=500Hz, 4=1000Hz)
Data[8+3]   = Effect mode   (see Effects table)
Data[8+4]   = Brightness    (0-100)
Data[8+5]   = Speed         (lower=faster, see Speed table)
Data[8+24..32] = Spectrum mode flags (set ALL to 0 to disable rainbow overlay)
Data[8+128] = LED Status    (1=ON, 2=backlight off, 3=all off)
```

### 0x06 - Enable EP2

Enables endpoint 2 for communication. Required during initialization.

```
Data[0] = 0x07
Data[1] = 0x06
Data[2] = 0x01  (Enable)
```

### 0x07 - Live LED Data (AP Mode)

Sends per-key RGB data directly to LEDs. **Temporary** — keyboard's built-in effect will override unless sent continuously (~30fps).

```
Data[0]         = 0x07
Data[1]         = 0x07
Data[2]         = 0x00       (Page 0)
Data[8+i]       = Red[i]     (i = LED index, 0-69)
Data[8+i+70]    = Green[i]
Data[8+i+140]   = Blue[i]
```

### 0x08 - Store Custom LED Color

Stores per-key color data for custom mode. Must be sent BEFORE switching to custom mode (effect 15).

```
Data[0]         = 0x07
Data[1]         = 0x08
Data[2]         = 0x01       (Profile 1)
Data[3]         = Custom #   (0-based profile index)
Data[8+i]       = Red[i]     (i = LED index, 0-69)
Data[8+i+70]    = Green[i]
Data[8+i+140]   = Blue[i]
```

### 0x09 - Store Custom LED Frame

Stores frame activation bitmap. Defines which keys are active in each animation frame.

```
Data[0]         = 0x07
Data[1]         = 0x09
Data[2]         = 0x01       (Profile 1)
Data[3]         = Custom #   (0-based profile index)
Data[8]         = Total frame count
Data[8+1+f*9+byte] |= (1 << bit)   (f=frame index, byte=keyIndex/8, bit=keyIndex%8)
Data[8+182+f*2] = Frame time (low byte)
Data[8+183+f*2] = Frame time (high byte)
```

### 0x0a - Store Custom LED Effect

Stores per-key effect type for custom mode.

```
Data[0]         = 0x07
Data[1]         = 0x0a
Data[2]         = 0x01       (Profile 1)
Data[3]         = Custom #   (0-based profile index)
Data[8+i]       = Effect type per key (2=static, 0=cycle, 1=breath)
Data[8+i+70]    = Speed per key
Data[8+i+140]   = Breath extinguish per key
```

### 0x82 - Read Device Settings

Reads current device settings. Response via `HIDIOCGFEATURE` ioctl.

```
Data[0] = 0x07
Data[1] = 0x82
Data[2] = 0x01  (Profile 1)
```

Response layout:
```
Byte 11  = Current effect mode
Byte 12  = Brightness
Byte 13  = Speed
Byte 136 = LED Status
```

## Built-in Effects

| ID | Name | Colors | Default Color |
|----|------|--------|---------------|
| 0 | Wave | 8 | Rainbow gradient |
| 1 | Breath | 2 | — |
| 2 | Cycle (Rainbow) | — | Rainbow (no custom colors) |
| 3 | Starlight | 1 | Blue |
| 4 | Encounter | 2 | — |
| 5 | Rain | 1 | — |
| 6 | Pulse | 2 | — |
| 7 | Cross | 2 | — |
| 8 | Trigger | 2 | — |
| 9 | Ripple | 2 | — |
| 10 | Blossom | 2 | **Ignores custom colors** (always rainbow) |
| 11 | Game Mode | — | — |
| 12 | Static/Lighting | 1 | — |
| 15 | Custom Mode | per-key | — |

## Speed Ranges

Lower value = faster. Each effect has its own range.

| Effect | Min (fastest) | Max (slowest) | Sweet Spot |
|--------|--------------|---------------|------------|
| Wave | 2 | 102 | 20-50 |
| Breath | 0 | 100 | 30-60 |
| Cycle | 0 | 100 | 20-50 |
| Starlight | 0 | 100 | 50 |
| Encounter | 20 | 120 | 40-60 |
| Rain | 10 | 110 | 30-50 |
| Pulse | 10 | 110 | 30-50 |
| Cross | 0 | 100 | 30-50 |
| Trigger | 0 | 100 | 30-50 |
| Ripple | 10 | 110 | 10-20 |
| Blossom | 10 | 110 | 30-50 |

**Note:** Some effects (like Starlight) change color behavior when speed changes. Speed=0 or very high values may turn the effect off entirely.

## Brightness

- Range: **0-100** (values above 100 are clamped by firmware)
- Factory default: 10 (very dim!)
- Always set to 100 for best results

## Polling Rate

Stored at `Data[8+0]` in the write settings command (0x02).

| Value | Rate |
|-------|------|
| 1 | 125 Hz |
| 2 | 250 Hz |
| 3 | 500 Hz |
| 4 | 1000 Hz |

Always set to `4` (1000Hz) for maximum responsiveness.

## Spectrum Mode Flags

Bytes `Data[8+24]` to `Data[8+32]` control per-effect spectrum/rainbow overlay.
**Set ALL to 0** to disable rainbow and use only the configured colors.

```
Data[8+24] = Breath spectrum
Data[8+25] = Starlight spectrum
Data[8+26] = Encounter spectrum
Data[8+27] = Rain spectrum
Data[8+28] = Pulse spectrum
Data[8+29] = Cross spectrum
Data[8+30] = Trigger spectrum
Data[8+31] = Ripple spectrum
Data[8+32] = Bloom/Blossom spectrum
```

## Effect Color Slots

Each built-in effect has specific color slots. Layout: `R1 [R2..] G1 [G2..] B1 [B2..]`

| Effect | ID | Offset | Colors |
|--------|-----|--------|--------|
| Breath | 1 | 33 | 2 |
| Starlight | 3 | 39 | 1 |
| Encounter | 4 | 42 | 2 |
| Rain | 5 | 48 | 1 |
| Pulse | 6 | 51 | 2 |
| Cross | 7 | 57 | 2 |
| Trigger | 8 | 63 | 2 |
| Ripple | 9 | 69 | 2 |
| Blossom | 10 | 75 | 2 (ignored by firmware) |
| Static | 12 | 81 | 1 |
| Wave | 0 | 84 | 8 |

Example — Ripple red+blue:
```python
data[8+69] = 255   # R1 = red
data[8+70] = 0     # R2 = blue
data[8+71] = 0     # G1
data[8+72] = 0     # G2
data[8+73] = 0     # B1
data[8+74] = 255   # B2
```

## Custom Per-Key RGB Flow

**Two critical rules:**
1. **Factory reset first** (`0x01` with `0xFF`) — old custom data persists and won't be overwritten
2. **Send data BEFORE switching mode** — color/frame/effect data must be stored before activating custom mode

Full sequence:
1. Factory reset (`0x01`, `Data[2]=0xFF`), wait 2 seconds
2. Send color data (`0x08`) for each profile
3. Send frame bitmap (`0x09`) for each profile — all keys active, effect type 2 (static)
4. Send effect type (`0x0a`) for each profile
5. Read settings (`0x82`)
6. Write settings (`0x02`) with:
   - `Data[8+3] = 15` (custom mode)
   - `Data[8+126] = N` (total custom profiles)
   - `Data[8+127] = 0` (current profile)
   - `Data[8+128] = 1` (LED ON)

## Animation

**Animation is PC-driven**, not keyboard-stored. The keyboard firmware does NOT cycle through frames or profiles automatically.

- **Stored custom mode (effect 15)**: Static per-key colors only
- **Per-key effects**: Each key can independently use static (2), breathing (1), or rainbow cycle (0) — these DO animate on the keyboard
- **Live animation**: Use command `0x07 0x07` in a loop (~30fps) from a background daemon
- The Windows software uses `setInterval(update, 10)` (100fps) to compute and send animation frames

For animated effects on Linux, either:
1. Use per-key effect types (breath/cycle) which animate on-keyboard
2. Run a background service sending live LED frames continuously

## LED Key Matrix (70 positions, 61 keys)

Layout is column-major, 5 rows × 14 columns:

```
Index  Key          Index  Key          Index  Key
─────  ───          ─────  ───          ─────  ───
  0    ESC            25   5              50   0
  1    TAB            26   T              51   P
  2    CAPS           27   G              52   ;
  3    LSHIFT         28   V              53   .
  4    LCTRL          29   SPACE          54   RALT
  5    1              30   6              55   -
  6    Q              31   Y              56   [
  7    A              32   H              57   '
  9    WIN            33   B              58   /
 10    2              35   7              59   BOOK
 11    W              36   U              60   =
 12    S              37   J              61   ]
 13    Z              38   N              64   RCTRL
 14    LALT           40   8              65   BKSP
 15    3              41   I              66   \  (k29)
 16    E              42   K              67   ENTER
 17    D              43   M              68   RSHIFT
 18    X              45   9              69   FN
 20    4              46   O
 21    R              47   L
 22    F              48   ,
 23    C
```

Indices 8, 19, 24, 34, 39, 44, 49, 62, 63 are empty (no key).

RGB data layout per key:
```
Red[i]   = Data[8 + i]
Green[i] = Data[8 + i + 70]
Blue[i]  = Data[8 + i + 140]
```

## Quirks & Gotchas

- **Factory reset required** before writing new custom per-key data (old data persists in flash)
- **Spectrum flags must be cleared** (bytes 24-32 = 0) to prevent unwanted rainbow overlay
- **Polling rate** should always be set to 4 (1000Hz) when writing settings
- **Blossom ignores custom colors** — always uses internal rainbow
- **Starlight changes color behavior with speed** — some speed values alter the color output
- **Speed 0 or max may turn effects off** — use values within the documented range
- **Brightness factory default is 10** — always set to 100 explicitly
- **Brute-forcing unknown commands can crash the keyboard** — stick to documented commands, use factory reset to recover

## Key Remapping — Command 0x03

Sends the full key matrix to the keyboard. Each key position holds an HID keycode.

```
Data[0] = 0x07
Data[1] = 0x03          # SendKeyMatrix
Data[2] = Profile ID
Data[3] = 0
Data[8..77]   = Normal layer keycodes (70 bytes, one per matrix position)
Data[78..147]  = FN layer keycodes (70 bytes)
Data[148..217] = Advanced/Custom LED assignment (70 bytes)
```

Each byte is a standard USB HID keycode (e.g. A=0x04, ESC=0x29).

## Macros — Command 0x05

Stores a macro sequence on a key. The trigger key must be set to 0xB2 (macro mode) in the key matrix.

```
Data[0] = 0x07
Data[1] = 0x05          # SetMacroKey
Data[2] = Profile ID
Data[3] = Key index     # Which key triggers the macro
Data[8..263] = Macro data (256 bytes)
```

### Macro Data Format

```
Byte 0-1:  Repeat count (16-bit big-endian, 1-65535)
Then 3 bytes per action (max 84 actions):
  Byte 0:  delay_high | 0x80 if key DOWN (0x00 if key UP)
  Byte 1:  delay_low  (minimum 20ms, 16-bit total with high byte)
  Byte 2:  HID keycode
```

### Macro Limits

- Max buffer: 256 bytes
- Max actions: (256 - 2) / 3 = **84 actions**
- Max key pairs: ~**42 press+release** combos
- Min delay: **20ms** per action
- Max repeat: **65535** times
- Supports: letters, modifiers, combos, mouse clicks
- No conditionals, no mouse movement, no loops within macro

### Common HID Keycodes

| Key | HID | Key | HID | Key | HID |
|-----|-----|-----|-----|-----|-----|
| A | 0x04 | 1 | 0x1E | ESC | 0x29 |
| B | 0x05 | 2 | 0x1F | Enter | 0x28 |
| C | 0x06 | 3 | 0x20 | Tab | 0x2B |
| D | 0x07 | 4 | 0x21 | Space | 0x2C |
| ... | ... | 0 | 0x27 | Backspace | 0x2A |
| Z | 0x1D | F1 | 0x3A | Delete | 0x4C |
| Ctrl | 0xE0 | F12 | 0x45 | CapsLock | 0x39 |
| Shift | 0xE1 | Up | 0x52 | Insert | 0x49 |
| Alt | 0xE2 | Down | 0x51 | Home | 0x4A |
| Win | 0xE3 | Left | 0x50 | End | 0x4D |
| - | 0x2D | Right | 0x4F | PageUp | 0x4B |
| = | 0x2E | [ | 0x2F | PageDown | 0x4E |
| ; | 0x33 | ] | 0x30 | PrintScr | 0x46 |
| ' | 0x34 | \ | 0x31 | Menu | 0x65 |
| , | 0x36 | / | 0x38 | LClick | 0xB7 |
| . | 0x37 | ` | 0x35 | RClick | 0xB8 |

## Linux Setup

### USB Permissions

```bash
# /etc/udev/rules.d/99-gammakay61-rgb.rules
SUBSYSTEMS=="usb", ATTRS{idVendor}=="1ea7", ATTRS{idProduct}=="9018", MODE="0666"
KERNEL=="hidraw*", ATTRS{idVendor}=="1ea7", MODE="0666"
```

### USB Monitor (Wireshark)

```bash
sudo modprobe usbmon
# /etc/udev/rules.d/99-usbmon.rules
KERNEL=="usbmon*", MODE="0666"
```

### Python Dependencies

```bash
sudo pacman -S python-hidapi   # Arch
# or: pip install hidapi
```

### IOCTL Constants (Linux)

```python
HIDIOCSFEATURE = lambda length: 0xC0004806 | (length << 16)  # Set Feature Report
HIDIOCGFEATURE = lambda length: 0xC0004807 | (length << 16)  # Get Feature Report
```

## Scripts

### `gammakay.py` — All-in-one CLI tool

```bash
# Effects with custom colors
gammakay.py effect ripple --color1 0,0,255 --color2 255,0,0 --speed 10
gammakay.py effect cross --color1 255,255,255 --color2 0,255,0
gammakay.py effect starlight --color1 255,255,255 --speed 50
gammakay.py effect wave --speed 20 --brightness 100
gammakay.py effect cycle

# Static color
gammakay.py color 148 0 211                               # Purple
gammakay.py color 255 0 0                                  # Red

# Per-key presets (stored on keyboard)
gammakay.py perkey gaming                                  # WASD red, space blue
gammakay.py perkey vim                                     # HJKL green
gammakay.py perkey rainbow                                 # Row-by-row rainbow
gammakay.py perkey custom my_colors.json                   # Custom JSON

# Macros (stored on keyboard)
gammakay.py macro esc "ctrl+shift+t"                       # ESC = reopen tab
gammakay.py macro caps "alt+tab"                           # Caps = Alt+Tab
gammakay.py macro n1 "gg" --repeat 1 --delay 50           # 1 key types "gg"
gammakay.py macro n2 "ctrl+c,ctrl+v" --delay 30           # 2 key = copy+paste

# Key remapping (stored on keyboard)
gammakay.py remap caps esc                                 # Caps -> ESC
gammakay.py remap esc caps                                 # ESC -> Caps

# Live animation (PC-driven, Ctrl+C to stop)
gammakay.py live rainbow_wave
gammakay.py live breathing_rows
gammakay.py live pulse

# Utilities
gammakay.py info                                           # Show current settings
gammakay.py reset                                          # Factory reset
```

### Custom JSON format for per-key colors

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

## Source

Reverse engineered from the MK Series Electron app (`app.asar`), specifically:
- `backend/protocol/device/keyborad/MK61Series.js` — main keyboard protocol
- `backend/protocol/nodeDriver/HID.js` — HID communication layer
- `backend/protocol/service/Spectrum/SpecService.js` — computed effects engine
- `backend/protocol/service/Spectrum/CustomKeyEffects.js` — per-key animation engine
- `backend/others/SKLayouts.js` — key matrix layout and profile defaults
- `backend/others/SupportData.js` — device support database
