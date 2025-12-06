import serial
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# -------- CONFIGURE THIS --------
PORT = "/dev/ttyACM0"   # e.g. "COM5" on Windows, "/dev/ttyACM0" on Linux
BAUD = 115200           # must match your Pico build
TIMEOUT = 1
MAX_DIST = 3000         # mm (your "no target" distance)
# -------------------------------

ser = serial.Serial(PORT, BAUD, timeout=TIMEOUT)

fig, ax = plt.subplots()

# Initial dummy data (8x8)
Z = np.ones((8, 8)) * MAX_DIST

# We’ll plot as an image with a colorbar
im = ax.imshow(
    Z,
    vmin=0,
    vmax=MAX_DIST,
    cmap="inferno",     # nice heatmap; near = bright, far = dark (we’ll invert)
    origin="lower",     # so row 0 is at bottom
    interpolation="nearest",  # change to "bilinear" for smoother look
)

cbar = plt.colorbar(im, ax=ax)
cbar.set_label("Distance (mm)")

ax.set_title("VL53L8CX 8x8 Depth Map")
ax.set_xlabel("X (zone)")
ax.set_ylabel("Y (zone)")
ax.set_xticks(range(8))
ax.set_yticks(range(8))


def parse_distance_line(line: str):
    """
    Takes a line like '>distance:123,456,...,' and returns an (8,8) array.
    Returns None if it doesn't match.
    """
    if not line.startswith(">distance:"):
        return None

    try:
        data_str = line.split(":", 1)[1]
        parts = [p for p in data_str.split(",") if p.strip() != ""]
        if len(parts) != 64:
            return None

        vals = [int(p) for p in parts]
        arr = np.array(vals, dtype=np.float32).reshape(8, 8)
        return arr
    except Exception:
        return None


def update(frame):
    global Z

    while True:
        raw = ser.readline()
        if not raw:
            # No data this round
            return im

        try:
            line = raw.decode(errors="ignore").strip()
        except UnicodeDecodeError:
            continue

        arr = parse_distance_line(line)
        if arr is None:
            # Some other debug text, ignore
            # print("DEBUG:", line)
            continue

        # Replace 3000 / invalid readings with NaN so they show as blank
        arr[arr >= MAX_DIST] = np.nan

        # If you want “near = bright/hot, far = dark/cold”
        # we can invert distance by doing:
        #   display = MAX_DIST - arr
        # but we must keep NaNs as NaNs.
        display = MAX_DIST - arr
        # Where arr is NaN, also keep NaN
        display[np.isnan(arr)] = np.nan

        Z = display

        im.set_data(Z)
        # Optionally rescale colorbar automatically:
        # im.set_clim(vmin=np.nanmin(Z), vmax=np.nanmax(Z))

        ax.set_title("VL53L8CX 8x8 Depth Map (closest = brightest)")
        break

    return im


ani = FuncAnimation(fig, update, interval=50)  # update every 50 ms
plt.show()

