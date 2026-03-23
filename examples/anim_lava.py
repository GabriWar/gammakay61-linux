# Lava lamp effect
def color(t, col, row):
    blob1 = sin(t * 0.02 + col * 0.4) * cos(t * 0.015 + row * 0.6)
    blob2 = cos(t * 0.025 + col * 0.3 + row * 0.2) * sin(t * 0.03)
    v = (blob1 + blob2 + 2) / 4  # 0 to 1

    # Red to purple gradient based on value
    r = int(255 * v)
    g = 0
    b = int(180 * (1 - v))
    return (r, g, b)
