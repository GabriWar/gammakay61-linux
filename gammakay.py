#!/usr/bin/env python3
"""
Gammakay61 (SK61L) Keyboard Controller for Linux
Reverse-engineered USB HID protocol

Usage:
  gammakay.py effect <name> [--brightness N] [--speed N]
  gammakay.py effect <name> --color1 R,G,B --color2 R,G,B
  gammakay.py color <R> <G> <B> [--brightness N]
  gammakay.py perkey <preset>
  gammakay.py perkey custom <json_file>
  gammakay.py macro <key> <sequence> [--repeat N] [--delay MS]
  gammakay.py remap <key> <target>
  gammakay.py reset
  gammakay.py info
  gammakay.py live <preset>

Effects:  wave, breath, cycle, starlight, encounter, rain,
          pulse, cross, trigger, ripple, blossom, static

Perkey presets: gaming, vim, rainbow, off

Live presets: rainbow_wave, breathing_rows, pulse
  (Runs continuously - Ctrl+C to stop, falls back to stored effect)

Examples:
  gammakay.py effect ripple --color1 255,0,0 --color2 0,0,255
  gammakay.py effect cycle --speed 80
  gammakay.py color 148 0 211
  gammakay.py perkey gaming
  gammakay.py perkey custom my_colors.json
  gammakay.py macro esc "ctrl+shift+t"
  gammakay.py macro caps "alt+tab"
  gammakay.py macro n1 "gg" --repeat 1 --delay 50
  gammakay.py remap caps esc
  gammakay.py remap esc caps
  gammakay.py live rainbow_wave
  gammakay.py reset
"""
import os, fcntl, array, time, sys, json, math, signal

try:
    import hid
except ImportError:
    print("Missing python-hidapi: sudo pacman -S python-hidapi")
    sys.exit(1)

# ── Device Constants ──────────────────────────────────────────────
VID = 0x1EA7
PID = 0x9018
KM = 70  # Key matrix length
HIDIOCSFEATURE = lambda length: 0xC0004806 | (length << 16)
HIDIOCGFEATURE = lambda length: 0xC0004807 | (length << 16)

# ── Key Map ───────────────────────────────────────────────────────
KEY_MAP = {
    'esc':0,'tab':1,'caps':2,'lshift':3,'lctrl':4,
    'n1':5,'q':6,'a':7,'win':9,
    'n2':10,'w':11,'s':12,'z':13,'lalt':14,
    'n3':15,'e':16,'d':17,'x':18,
    'n4':20,'r':21,'f':22,'c':23,
    'n5':25,'t':26,'g':27,'v':28,'space':29,
    'n6':30,'y':31,'h':32,'b':33,
    'n7':35,'u':36,'j':37,'n':38,
    'n8':40,'i':41,'k':42,'m':43,
    'n9':45,'o':46,'l':47,'comma':48,
    'n0':50,'p':51,'sem':52,'dot':53,'ralt':54,
    'minus':55,'lqu':56,'quo':57,'qmark':58,'book':59,
    'plus':60,'rqu':61,'rctrl':64,
    'bksp':65,'k29':66,'enter':67,'rshift':68,'fn':69
}
ALL_KEYS = list(KEY_MAP.values())

ROWS = {
    1: ['esc','n1','n2','n3','n4','n5','n6','n7','n8','n9','n0','minus','plus','bksp'],
    2: ['tab','q','w','e','r','t','y','u','i','o','p','lqu','rqu','k29'],
    3: ['caps','a','s','d','f','g','h','j','k','l','sem','quo','enter'],
    4: ['lshift','z','x','c','v','b','n','m','comma','dot','qmark','rshift'],
    5: ['lctrl','win','lalt','space','ralt','book','rctrl','fn'],
}

# ── Effects ───────────────────────────────────────────────────────
EFFECTS = {
    'wave':0, 'breath':1, 'cycle':2, 'starlight':3,
    'encounter':4, 'rain':5, 'pulse':6, 'cross':7,
    'trigger':8, 'ripple':9, 'blossom':10, 'static':12,
}

# Color offsets and counts per effect
EFFECT_COLORS = {
    0:  (84, 8),  # wave
    1:  (33, 2),  # breath
    3:  (39, 1),  # starlight
    4:  (42, 2),  # encounter
    5:  (48, 1),  # rain
    6:  (51, 2),  # pulse
    7:  (57, 2),  # cross
    8:  (63, 2),  # trigger
    9:  (69, 2),  # ripple
    10: (75, 2),  # blossom
    12: (81, 1),  # static
}

# ── Default Key Matrices (from SKLayouts.js) ─────────────────────
NORMAL_MATRIX_DEFAULT = [
    0x29, 0x2b, 0x39, 0xe1, 0xe0, 0x1e, 0x14, 0x04,
    0x00, 0xe3, 0x1f, 0x1a, 0x16, 0x1d, 0xe2, 0x20, 0x08, 0x07, 0x1b, 0x00, 0x21, 0x15, 0x09, 0x06,
    0x00, 0x22, 0x17, 0x0a, 0x19, 0x2c, 0x23, 0x1c, 0x0b, 0x05, 0x00, 0x24, 0x18, 0x0d, 0x11, 0x00,
    0x25, 0x0c, 0x0e, 0x10, 0x00, 0x26, 0x12, 0x0f, 0x36, 0x00, 0x27, 0x13, 0x33, 0x37, 0xe6, 0x2d,
    0x2f, 0x34, 0x38, 0x65, 0x2e, 0x30, 0x00, 0x00, 0xe4, 0x2a, 0x31, 0x28, 0xe5, 0xac
]

FN_MATRIX_DEFAULT = [
    0x35, 0x00, 0x39, 0xe1, 0xe0, 0x3a, 0xad, 0xa7,
    0x00, 0xb1, 0x3b, 0xae, 0xa6, 0x1d, 0xe2, 0x3c, 0xaf, 0xa8,
    0x1b, 0x00, 0x3d, 0xb0, 0xa9, 0x06, 0x00, 0x3e, 0x17, 0xaa, 0x19, 0xf3, 0x3f, 0x1c, 0xab, 0x05,
    0x00, 0x40, 0x46, 0x49, 0xb5, 0x00, 0x41, 0x47, 0x4a, 0x4c, 0x00, 0x42, 0x48, 0x4b, 0x4d, 0x00,
    0x43, 0xd7, 0xde, 0x4e, 0x50, 0x44, 0xd6, 0xdf, 0x52, 0x51, 0x45, 0xf8, 0x00, 0x00, 0x4f, 0xf9,
    0xd9, 0xfc, 0xe5, 0xac
]

# ── Per-Key Presets ───────────────────────────────────────────────
# ── HID Keycodes ──────────────────────────────────────────────────
HID_KEYS = {
    # Letters
    'a':0x04,'b':0x05,'c':0x06,'d':0x07,'e':0x08,'f':0x09,'g':0x0A,
    'h':0x0B,'i':0x0C,'j':0x0D,'k':0x0E,'l':0x0F,'m':0x10,'n':0x11,
    'o':0x12,'p':0x13,'q':0x14,'r':0x15,'s':0x16,'t':0x17,'u':0x18,
    'v':0x19,'w':0x1A,'x':0x1B,'y':0x1C,'z':0x1D,
    # Numbers
    '1':0x1E,'2':0x1F,'3':0x20,'4':0x21,'5':0x22,
    '6':0x23,'7':0x24,'8':0x25,'9':0x26,'0':0x27,
    # Modifiers
    'ctrl':0xE0,'lctrl':0xE0,'rctrl':0xE4,
    'shift':0xE1,'lshift':0xE1,'rshift':0xE5,
    'alt':0xE2,'lalt':0xE2,'ralt':0xE6,
    'win':0xE3,'lwin':0xE3,'rwin':0xE7,'super':0xE3,
    # Special keys
    'esc':0x29,'enter':0x28,'tab':0x2B,'space':0x2C,
    'backspace':0x2A,'bksp':0x2A,'delete':0x4C,'del':0x4C,
    'insert':0x49,'home':0x4A,'end':0x4D,
    'pageup':0x4B,'pgup':0x4B,'pagedown':0x4E,'pgdn':0x4E,
    'capslock':0x39,'caps':0x39,
    'printscreen':0x46,'prtsc':0x46,
    'scrolllock':0x47,'pause':0x48,'break':0x48,
    'menu':0x65,
    # Arrow keys
    'up':0x52,'down':0x51,'left':0x50,'right':0x4F,
    # F keys
    'f1':0x3A,'f2':0x3B,'f3':0x3C,'f4':0x3D,'f5':0x3E,'f6':0x3F,
    'f7':0x40,'f8':0x41,'f9':0x42,'f10':0x43,'f11':0x44,'f12':0x45,
    # Punctuation
    '-':0x2D,'minus':0x2D,'=':0x2E,'equal':0x2E,
    '[':0x2F,'lbracket':0x2F,']':0x30,'rbracket':0x30,
    '\\':0x31,'backslash':0x31,
    ';':0x33,'semicolon':0x33,"'":0x34,'quote':0x34,
    '`':0x35,'tilde':0x35,'~':0x35,
    ',':0x36,'comma':0x36,'.':0x37,'dot':0x37,
    '/':0x38,'slash':0x38,
    # Mouse (special HID codes for this keyboard)
    'lclick':0xB7,'rclick':0xB8,'mclick':0xB9,
    'mouse_back':0xBA,'mouse_forward':0xBB,
}

# Reverse lookup: HID code -> key name
HID_TO_NAME = {}
for _name, _code in HID_KEYS.items():
    if _code not in HID_TO_NAME:
        HID_TO_NAME[_code] = _name

PRESETS = {
    'gaming': {
        'default': (148, 0, 211),
        'w': (255, 0, 0), 'a': (255, 0, 0), 's': (255, 0, 0), 'd': (255, 0, 0),
        'space': (0, 100, 255), 'esc': (255, 165, 0), 'enter': (0, 255, 0),
    },
    'vim': {
        'default': (40, 40, 40),
        'h': (0, 255, 0), 'j': (0, 255, 0), 'k': (0, 255, 0), 'l': (0, 255, 0),
        'esc': (255, 0, 0), 'i': (255, 255, 0), 'enter': (0, 200, 255),
    },
    'rainbow': {
        **{k: (255,0,0) for k in ROWS[1]},
        **{k: (255,127,0) for k in ROWS[2]},
        **{k: (255,255,0) for k in ROWS[3]},
        **{k: (0,255,0) for k in ROWS[4]},
        **{k: (0,100,255) for k in ROWS[5]},
    },
    'off': {'default': (0, 0, 0)},
}

# ── HID Communication ────────────────────────────────────────────
class Gammakay61:
    def __init__(self):
        self.fd = None
        self.path = None

    def connect(self):
        devices = hid.enumerate(VID, PID)
        for dev in devices:
            if dev['usage_page'] == 0xFF01 and dev['usage'] == 0x01:
                self.path = dev['path'].decode()
                break
        if not self.path:
            print("Keyboard not found!")
            sys.exit(1)
        self.fd = os.open(self.path, os.O_RDWR)

    def close(self):
        if self.fd is not None:
            os.close(self.fd)

    def send(self, data):
        buf = array.array('B', data)
        fcntl.ioctl(self.fd, HIDIOCSFEATURE(264), buf)

    def read_settings(self):
        data = bytearray(264)
        data[0] = 0x07; data[1] = 0x82; data[2] = 0x01
        self.send(data); time.sleep(0.05)
        buf = array.array('B', bytearray(264))
        buf[0] = 0x07
        fcntl.ioctl(self.fd, HIDIOCGFEATURE(264), buf)
        return bytes(buf)

    def factory_reset(self):
        data = bytearray(264)
        data[0] = 0x07; data[1] = 0x01; data[2] = 0xFF
        self.send(data)
        time.sleep(2)

    def set_polling_rate_max(self, settings_data):
        """Set polling rate to 1000Hz (value 4)"""
        settings_data[8 + 0] = 4

    def write_settings(self, effect, brightness=100, speed=50,
                       color1=None, color2=None,
                       total_custom=0xFF, current_custom=1, led_on=True):
        settings = self.read_settings()
        data = bytearray(264)
        data[0] = 0x07; data[1] = 0x02; data[2] = 0x01
        for i in range(256):
            if 7 + i < len(settings):
                data[8 + i] = settings[7 + i]

        self.set_polling_rate_max(data)
        data[8 + 3] = effect
        data[8 + 4] = brightness
        data[8 + 5] = speed

        # Clear spectrum mode flags
        for i in range(24, 33):
            data[8 + i] = 0

        # Set effect colors
        if effect in EFFECT_COLORS and (color1 or color2):
            offset, num = EFFECT_COLORS[effect]
            if color1:
                data[8 + offset] = color1[0]
                data[8 + offset + num] = color1[1]
                data[8 + offset + num * 2] = color1[2]
            if color2 and num >= 2:
                data[8 + offset + 1] = color2[0]
                data[8 + offset + num + 1] = color2[1]
                data[8 + offset + num * 2 + 1] = color2[2]

        data[8 + 126] = total_custom
        data[8 + 127] = current_custom
        data[8 + 128] = 1 if led_on else 3

        self.send(data)

    def send_live_frame(self, rgb_data):
        """Send live per-key RGB frame (command 0x07 0x07)"""
        data = bytearray(264)
        data[0] = 0x07; data[1] = 0x07; data[2] = 0
        for idx in ALL_KEYS:
            r, g, b = rgb_data.get(idx, (0, 0, 0))
            data[8 + idx] = r
            data[8 + idx + KM] = g
            data[8 + idx + KM * 2] = b
        self.send(data)

    def _build_key_matrix(self, normal_mods=None, fn_mods=None):
        """
        Build full key matrix from defaults with optional modifications.
        normal_mods: dict of {matrix_index: hid_keycode} for normal layer
        fn_mods: dict of {matrix_index: hid_keycode} for FN layer
        """
        normal = list(NORMAL_MATRIX_DEFAULT)
        fn = list(FN_MATRIX_DEFAULT)

        if normal_mods:
            for idx, code in normal_mods.items():
                normal[idx] = code
        if fn_mods:
            for idx, code in fn_mods.items():
                fn[idx] = code

        data = bytearray(264)
        data[0] = 0x07; data[1] = 0x03; data[2] = 0x01; data[3] = 0

        for i in range(KM):
            data[8 + i] = normal[i]          # Normal layer
            data[8 + KM + i] = fn[i]         # FN layer
            data[8 + KM * 2 + i] = 0x00      # Advanced layer

        self.send(data)
        time.sleep(0.3)

    def send_macro(self, trigger_key, actions, repeat=1, fn_layer=True):
        """
        Send a macro to a key.
        trigger_key: key name (e.g. 'esc', 'caps', 'g')
        actions: list of (is_down, delay_ms, hid_keycode) tuples
        repeat: number of times to repeat (1-65535)
        fn_layer: if True, macro is on FN+key; if False, replaces the normal key
        """
        if trigger_key not in KEY_MAP:
            print(f"Unknown trigger key: {trigger_key}")
            return

        key_idx = KEY_MAP[trigger_key]

        # Step 1: Update key matrix - set trigger key to macro mode (0xB2)
        if fn_layer:
            self._build_key_matrix(fn_mods={key_idx: 0xB2})
        else:
            self._build_key_matrix(normal_mods={key_idx: 0xB2})

        # Step 2: Build and send macro data
        macro_buf = bytearray(256)
        macro_buf[0] = (repeat >> 8) & 0xFF
        macro_buf[1] = repeat & 0xFF

        for i, (is_down, delay_ms, keycode) in enumerate(actions):
            if 2 + i * 3 + 2 >= 256:
                print(f"  Warning: macro too long, truncated at {i} actions")
                break
            delay_ms = max(delay_ms, 20)
            high = (delay_ms >> 8) & 0x7F
            if is_down:
                high |= 0x80
            macro_buf[2 + i * 3 + 0] = high
            macro_buf[2 + i * 3 + 1] = delay_ms & 0xFF
            macro_buf[2 + i * 3 + 2] = keycode

        data = bytearray(264)
        data[0] = 0x07; data[1] = 0x05; data[2] = 0x01
        data[3] = (KM + key_idx) if fn_layer else key_idx

        for i in range(256):
            data[8 + i] = macro_buf[i]

        self.send(data)
        time.sleep(0.2)

    def remap_key(self, source_key, target_key, fn_layer=False):
        """
        Remap a key to another key.
        source_key: key name to remap (e.g. 'caps')
        target_key: key name to map to (e.g. 'esc')
        fn_layer: if True, remap on FN layer
        """
        if source_key not in KEY_MAP:
            print(f"Unknown source key: {source_key}")
            return
        if target_key.lower() not in HID_KEYS:
            print(f"Unknown target key: {target_key}")
            return

        source_idx = KEY_MAP[source_key]
        target_hid = HID_KEYS[target_key.lower()]

        if fn_layer:
            self._build_key_matrix(fn_mods={source_idx: target_hid})
        else:
            self._build_key_matrix(normal_mods={source_idx: target_hid})

    def set_perkey(self, color_map):
        """Set stored per-key colors (requires factory reset)"""
        default = color_map.get('default', (0, 0, 0))

        self.factory_reset()

        # Color data (0x08)
        color = bytearray(264)
        color[0] = 0x07; color[1] = 0x08; color[2] = 0x01; color[3] = 0x00
        for idx in ALL_KEYS:
            color[8 + idx] = default[0]
            color[8 + idx + KM] = default[1]
            color[8 + idx + KM * 2] = default[2]
        for key_name, (r, g, b) in color_map.items():
            if key_name == 'default' or key_name not in KEY_MAP:
                continue
            idx = KEY_MAP[key_name]
            color[8 + idx] = r
            color[8 + idx + KM] = g
            color[8 + idx + KM * 2] = b
        self.send(color); time.sleep(0.2)

        # Frame data (0x09) - all keys active
        frame = bytearray(264)
        frame[0] = 0x07; frame[1] = 0x09; frame[2] = 0x01; frame[3] = 0x00
        frame[8] = 1
        for idx in ALL_KEYS:
            frame[8 + 1 + idx // 8] |= (1 << (idx % 8))
        frame[8 + 182] = 0xFF; frame[8 + 183] = 0xFF
        self.send(frame); time.sleep(0.2)

        # Effect data (0x0a) - all static
        effect = bytearray(264)
        effect[0] = 0x07; effect[1] = 0x0a; effect[2] = 0x01; effect[3] = 0x00
        for idx in ALL_KEYS:
            effect[8 + idx] = 2
        self.send(effect); time.sleep(0.2)

        # Switch to custom mode
        self.write_settings(15, total_custom=1, current_custom=0)


# ── CLI Commands ──────────────────────────────────────────────────

def cmd_effect(kb, args):
    name = args[0].lower()
    if name not in EFFECTS:
        print(f"Unknown effect: {name}")
        print("Available:", ', '.join(EFFECTS.keys()))
        return

    brightness = 100
    speed = 50
    color1 = None
    color2 = None

    i = 1
    while i < len(args):
        if args[i] == '--brightness' and i + 1 < len(args):
            brightness = int(args[i + 1]); i += 2
        elif args[i] == '--speed' and i + 1 < len(args):
            speed = int(args[i + 1]); i += 2
        elif args[i] == '--color1' and i + 1 < len(args):
            color1 = tuple(int(x) for x in args[i + 1].split(',')); i += 2
        elif args[i] == '--color2' and i + 1 < len(args):
            color2 = tuple(int(x) for x in args[i + 1].split(',')); i += 2
        else:
            i += 1

    effect_id = EFFECTS[name]
    kb.write_settings(effect_id, brightness, speed, color1, color2)
    print(f"Effect: {name} | brightness={brightness} | speed={speed}")
    if color1: print(f"  color1: {color1}")
    if color2: print(f"  color2: {color2}")


def cmd_color(kb, args):
    r, g, b = int(args[0]), int(args[1]), int(args[2])
    brightness = int(args[3]) if len(args) > 3 else 100
    kb.write_settings(12, brightness, color1=(r, g, b))
    print(f"Static: RGB({r},{g},{b}) | brightness={brightness}")


def cmd_perkey(kb, args):
    preset = args[0]
    if preset == 'custom' and len(args) > 1:
        with open(args[1]) as f:
            raw = json.load(f)
        color_map = {k: tuple(v) for k, v in raw.items()}
    elif preset in PRESETS:
        color_map = PRESETS[preset]
    else:
        print(f"Unknown preset: {preset}")
        print("Available:", ', '.join(PRESETS.keys()))
        return

    print(f"Applying per-key: {preset}")
    kb.set_perkey(color_map)
    print("Done!")


def cmd_reset(kb, args):
    print("Factory reset...")
    kb.factory_reset()
    print("Done!")


def cmd_info(kb, args):
    settings = kb.read_settings()
    effect_names = {v: k for k, v in EFFECTS.items()}
    effect_id = settings[11]
    print(f"Device: SK61L (Gammakay61)")
    print(f"Path: {kb.path}")
    print(f"Effect: {effect_id} ({effect_names.get(effect_id, 'custom' if effect_id==15 else 'unknown')})")
    print(f"Brightness: {settings[12]}")
    print(f"Speed: {settings[13]}")
    print(f"LED Status: {settings[8+128]}")
    print(f"Polling rate byte: {settings[8]} (4=1000Hz)")


def cmd_live(kb, args):
    preset = args[0] if args else 'rainbow_wave'

    def sigint_handler(sig, frame):
        print("\nStopping live mode...")
        sys.exit(0)
    signal.signal(signal.SIGINT, sigint_handler)

    print(f"Live mode: {preset} (Ctrl+C to stop)")

    t = 0
    while True:
        rgb = {}
        if preset == 'rainbow_wave':
            for name, idx in KEY_MAP.items():
                # Use key position for wave offset
                col = idx // 5
                hue = (t * 2 + col * 20) % 360
                r, g, b = hsv_to_rgb(hue, 1.0, 1.0)
                rgb[idx] = (r, g, b)

        elif preset == 'breathing_rows':
            for row_num, keys in ROWS.items():
                phase = (t * 3 + row_num * 60) % 360
                v = (math.sin(math.radians(phase)) + 1) / 2
                colors = [(255,0,0),(255,127,0),(255,255,0),(0,255,0),(0,100,255)]
                cr, cg, cb = colors[row_num - 1]
                for k in keys:
                    idx = KEY_MAP[k]
                    rgb[idx] = (int(cr * v), int(cg * v), int(cb * v))

        elif preset == 'pulse':
            phase = (t * 5) % 360
            v = (math.sin(math.radians(phase)) + 1) / 2
            for idx in ALL_KEYS:
                rgb[idx] = (int(148 * v), 0, int(211 * v))

        elif preset == 'hypno':
            for name, idx in KEY_MAP.items():
                col = idx // 5
                row = idx % 5
                diagonal = col * 20 + row * 30
                spiral = math.sin(t * 0.02 + col * 0.3) * 50
                hue = (t * 2.5 + diagonal + spiral) % 360
                r, g, b = hsv_to_rgb(hue, 1.0, 1.0)
                rgb[idx] = (r, g, b)

        elif preset == 'plasma':
            for name, idx in KEY_MAP.items():
                col = idx // 5
                row = idx % 5
                v1 = math.sin(t * 0.03 + col * 0.5)
                v2 = math.sin(t * 0.02 + row * 0.7 + col * 0.3)
                v3 = math.sin(t * 0.015 + math.sqrt((col-7)**2 + (row-2.5)**2) * 0.5)
                hue = ((v1 + v2 + v3) * 60 + t * 2) % 360
                r, g, b = hsv_to_rgb(hue, 1.0, 1.0)
                rgb[idx] = (r, g, b)

        elif preset == 'fire':
            for name, idx in KEY_MAP.items():
                col = idx // 5
                row = idx % 5
                flicker = math.sin(t * 0.1 + col * 1.3 + row * 0.7) * 0.3
                heat = max(0, 1.0 - row * 0.2 + flicker)
                hue = min(40, heat * 40)  # red to yellow
                r, g, b = hsv_to_rgb(hue, 1.0, min(1.0, heat))
                rgb[idx] = (r, g, b)

        elif preset == 'ocean':
            for name, idx in KEY_MAP.items():
                col = idx // 5
                row = idx % 5
                wave = math.sin(t * 0.03 + col * 0.4) * 0.3
                depth = 0.5 + 0.5 * math.sin(t * 0.02 + row * 0.5 + col * 0.2)
                hue = 180 + 40 * wave  # cyan to blue range
                r, g, b = hsv_to_rgb(hue, 0.8 + 0.2 * wave, 0.5 + 0.5 * depth)
                rgb[idx] = (r, g, b)

        else:
            # Try loading as custom script file
            if os.path.isfile(preset):
                spec = {}
                exec(open(preset).read(), {'math': math, 'sin': math.sin, 'cos': math.cos, 'sqrt': math.sqrt, 'hsv': hsv_to_rgb}, spec)
                if 'color' not in spec:
                    print(f"Custom script must define: color(t, col, row) -> (r, g, b)")
                    return
                for name, idx in KEY_MAP.items():
                    col = idx // 5
                    row = idx % 5
                    result = spec['color'](t, col, row)
                    rgb[idx] = (int(result[0]), int(result[1]), int(result[2]))
            else:
                print(f"Unknown live preset: {preset}")
                print("Available: rainbow_wave, breathing_rows, pulse, hypno, plasma, fire, ocean")
                print("Or pass a custom .py file with a color(t, col, row) -> (r,g,b) function")
                return

        kb.send_live_frame(rgb)
        time.sleep(0.03)
        t += 1


def hsv_to_rgb(h, s, v):
    h = h % 360
    c = v * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v - c
    if h < 60:    r, g, b = c, x, 0
    elif h < 120: r, g, b = x, c, 0
    elif h < 180: r, g, b = 0, c, x
    elif h < 240: r, g, b = 0, x, c
    elif h < 300: r, g, b = x, 0, c
    else:         r, g, b = c, 0, x
    return int((r + m) * 255), int((g + m) * 255), int((b + m) * 255)


# ── Main ──────────────────────────────────────────────────────────

def parse_key_sequence(seq):
    """
    Parse a key sequence string into macro actions.
    "ctrl+shift+t"  -> combo (all down, all up)
    "hello"         -> type each letter (down+up per char)
    "ctrl+c,ctrl+v" -> multiple combos separated by comma
    """
    actions = []

    # Check if it's a combo (contains +)
    parts = seq.split(',')
    for part in parts:
        part = part.strip()
        if '+' in part:
            # Combo: press all down, then release all up
            keys = [k.strip().lower() for k in part.split('+')]
            hid_codes = []
            for k in keys:
                if k in HID_KEYS:
                    hid_codes.append(HID_KEYS[k])
                else:
                    print(f"  Warning: unknown key '{k}' in combo")
            # Press all down
            for code in hid_codes:
                actions.append((True, 20, code))
            # Release all up (reverse order)
            for code in reversed(hid_codes):
                actions.append((False, 20, code))
        else:
            # Type string: each character down then up
            for ch in part:
                ch_lower = ch.lower()
                if ch_lower in HID_KEYS:
                    code = HID_KEYS[ch_lower]
                    actions.append((True, 30, code))   # key down
                    actions.append((False, 30, code))   # key up
                else:
                    print(f"  Warning: can't type '{ch}'")
    return actions


def cmd_macro(kb, args):
    if len(args) < 2:
        print("Usage: gammakay.py macro <trigger_key> <sequence> [options]")
        print()
        print("Options:")
        print("  --repeat N      Repeat macro N times (default: 1)")
        print("  --delay MS      Default delay between actions in ms (default: 50)")
        print("  --delays D1,D2  Per-letter delays: down,up,down,up,... (ms)")
        print("  --normal        Bind to normal layer (replaces key)")
        print()
        print("Sequence formats:")
        print('  "hello"          Type a string')
        print('  "ctrl+shift+t"   Key combo')
        print('  "ctrl+c,ctrl+v"  Multiple combos')
        print()
        print("Examples:")
        print('  gammakay.py macro g "claude" --delay 50')
        print('  gammakay.py macro g "claude" --delays 20,20,400,400,20,20,300,500,800,1500,20,20')
        print('  gammakay.py macro h "gabriel" --pauses 0,500,50,300,50,1500,50')
        print('  gammakay.py macro esc "ctrl+shift+t"')
        print('  gammakay.py macro caps "alt+tab"')
        print('  gammakay.py macro n1 "gg" --repeat 3')
        print('  gammakay.py macro caps esc --normal    # Replaces caps with esc')
        return

    trigger = args[0].lower()
    sequence = args[1]
    repeat = 1
    delay = 50
    per_delays = None
    pauses = None
    fn_layer = True

    i = 2
    while i < len(args):
        if args[i] == '--repeat' and i + 1 < len(args):
            repeat = int(args[i + 1]); i += 2
        elif args[i] == '--delay' and i + 1 < len(args):
            delay = int(args[i + 1]); i += 2
        elif args[i] == '--delays' and i + 1 < len(args):
            per_delays = [int(x) for x in args[i + 1].split(',')]
            i += 2
        elif args[i] == '--pauses' and i + 1 < len(args):
            pauses = [int(x) for x in args[i + 1].split(',')]
            i += 2
        elif args[i] == '--normal':
            fn_layer = False; i += 1
        else:
            i += 1

    actions = parse_key_sequence(sequence)

    # Apply delays
    if pauses:
        # --pauses: one value per letter = gap before that letter
        # Expands to: DOWN=pause, UP=20 for each letter
        new_actions = []
        letter_idx = 0
        for j in range(0, len(actions), 2):
            p = pauses[letter_idx] if letter_idx < len(pauses) else delay
            new_actions.append((actions[j][0], max(p, 20), actions[j][2]))      # DOWN with pause
            new_actions.append((actions[j+1][0], 20, actions[j+1][2]))           # UP quick
            letter_idx += 1
        actions = new_actions
    elif per_delays:
        for j in range(len(actions)):
            down, _, code = actions[j]
            d = per_delays[j] if j < len(per_delays) else delay
            actions[j] = (down, d, code)
    else:
        # Default: uniform delay on DOWN, quick UP
        new_actions = []
        for j in range(0, len(actions), 2):
            new_actions.append((actions[j][0], delay, actions[j][2]))
            new_actions.append((actions[j+1][0], 20, actions[j+1][2]))
            j += 2
        actions = new_actions

    max_actions = (256 - 2) // 3
    if len(actions) > max_actions:
        print(f"  Warning: sequence too long ({len(actions)} actions, max {max_actions})")
        actions = actions[:max_actions]

    layer = "FN+" if fn_layer else ""
    kb.send_macro(trigger, actions, repeat, fn_layer)
    print(f"Macro: {layer}{trigger} -> \"{sequence}\" (repeat={repeat}, {len(actions)} actions)")


def cmd_remap(kb, args):
    if len(args) < 2:
        print("Usage: gammakay.py remap <source_key> <target_key> [--fn]")
        print("  gammakay.py remap caps esc         # Normal layer")
        print("  gammakay.py remap caps esc --fn     # FN layer")
        return

    source = args[0].lower()
    target = args[1].lower()
    fn_layer = '--fn' in args
    layer = "FN+" if fn_layer else ""
    kb.remap_key(source, target, fn_layer)
    print(f"Remapped: {layer}{source} -> {target}")


COMMANDS = {
    'effect': cmd_effect,
    'color': cmd_color,
    'perkey': cmd_perkey,
    'macro': cmd_macro,
    'remap': cmd_remap,
    'reset': cmd_reset,
    'info': cmd_info,
    'live': cmd_live,
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(1)

    kb = Gammakay61()
    kb.connect()
    try:
        COMMANDS[sys.argv[1]](kb, sys.argv[2:])
    finally:
        kb.close()
