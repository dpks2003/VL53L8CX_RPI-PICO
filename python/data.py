import serial
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from matplotlib.animation import FuncAnimation

# ----- CONFIG -----
PORT = "/dev/ttyACM0"   # change to your port, e.g. "COM5" on Windows
BAUD = 115200           # must match your pico build
TIMEOUT = 1
# -------------------

ser = serial.Serial(PORT, BAUD, timeout=TIMEOUT)

# Precompute grid (indices 0..7)
cols = np.arange(8)
rows = np.arange(8)
X, Y = np.meshgrid(cols, rows)   # X: column index, Y: row index

fig = plt.figure()
ax = fig.add_subplot(111, projection="3d")

# Initial dummy data
Z = np.zeros((8, 8))

surf = ax.plot_surface(X, Y, Z)
ax.set_xlabel("X (zone)")
ax.set_ylabel("Y (zone)")
ax.set_zlabel("Distance (mm)")
ax.set_zlim(0, 3000)  # sensor range (tweak if you want)
ax.set_title("VL53L8CX 8x8 Depth Map")

def parse_distance_line(line: str):
    """
    Takes a line like '>distance:123,456,...,'
    and returns a (8,8) numpy array of ints.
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
    global Z, surf

    # Read lines until we find a distance frame
    while True:
        raw = ser.readline()
        if not raw:
            return surf  # nothing new

        try:
            line = raw.decode(errors="ignore").strip()
        except UnicodeDecodeError:
            continue

        arr = parse_distance_line(line)
        if arr is None:
            # not a distance line; ignore
            # you can also print it for debug if you want
            # print("DEBUG:", line)
            continue

        # Got a valid 8x8 frame
        Z = arr

        # Optional: treat "3000" as max / invalid and clamp
        Z = np.clip(Z, 0, 3000)

        # Clear and redraw
        ax.clear()
        ax.set_xlabel("X (zone)")
        ax.set_ylabel("Y (zone)")
        ax.set_zlabel("Distance (mm)")
        ax.set_zlim(0, 3000)
        ax.set_title("VL53L8CX 8x8 Depth Map")

        surf = ax.plot_surface(X, Y, Z)
        return surf

ani = FuncAnimation(fig, update, interval=50)  # ~20 FPS attempt
plt.show()

