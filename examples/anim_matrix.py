# Matrix-style green rain
def color(t, col, row):
    drop = (t * 0.15 + col * 2.7) % 8
    dist = abs(row - drop)
    if dist < 1.5:
        brightness = max(0, 1.0 - dist * 0.6)
        return (0, int(255 * brightness), 0)
    return (0, int(20 + 10 * sin(t * 0.05 + col)), 0)
