# Custom Gammakay61 animation
# Define color(t, col, row) -> (r, g, b)
# t = frame counter (increments every ~25ms)
# col = key column (0-13)
# row = key row (0-4)
# Available: sin, cos, sqrt, math, hsv(hue, sat, val) -> (r,g,b)

def color(t, col, row):
    # Diagonal rainbow wave
    hue = (t * 3 + col * 25 + row * 40) % 360
    return hsv(hue, 1.0, 1.0)
