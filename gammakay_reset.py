#!/usr/bin/env python3
"""Gammakay61 Factory Reset"""
import os, fcntl, array, time, hid

HIDIOCSFEATURE = lambda length: 0xC0004806 | (length << 16)

# Find control interface (usage_page=0xFF01, usage=0x01)
devices = hid.enumerate(0x1EA7, 0x9018)
path = None
for dev in devices:
    if dev['usage_page'] == 0xFF01 and dev['usage'] == 0x01:
        path = dev['path'].decode()
        break

if not path:
    print("Keyboard not found!")
    exit(1)

print(f"Found keyboard at {path}")
fd = os.open(path, os.O_RDWR)

# Factory reset: 0x07 0x01 0xFF
print("Sending factory reset...")
data = bytearray(264)
data[0] = 0x07
data[1] = 0x01
data[2] = 0xFF
buf = array.array('B', data)
fcntl.ioctl(fd, HIDIOCSFEATURE(264), buf)
time.sleep(2)

os.close(fd)
print("Done! Keyboard reset to factory defaults.")
