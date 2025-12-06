import serial
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from matplotlib.animation import FuncAnimation
from matplotlib.colors import BoundaryNorm
from matplotlib.cm import get_cmap

# ------------- CONFIG -------------
PORT = "/dev/ttyACM0"    # e.g. "COM5" on Windows
BAUD = 115200            # must match your Pico
TIMEOUT = 1
MAX_DIST = 3000          # your "no target" distance (mm)
# ----------------------------------

ser = serial.Serial(PORT, BAUD, timeout=TIMEOUT)

# 8x8 grid (X,Y are zone indices)
xs = np.arange(1, 9)
ys = np.arange(1, 9)
X, Y = np.meshgrid(xs, ys)

fig = plt.figure()
ax = fig.add_subplot(111, projection="3d")

# Color bands (tweak bounds to taste, these are in mm)
bounds = [0, 200, 400, 600, 800, 1000, 1200, 1500, 2000, 2500, 3000]
cmap = get_cmap("tab10")      # discrete, colorful like your example
norm = BoundaryNorm(bounds, cmap.N)

surf = None  # will hold the current surface


def parse_distance_line(line: str):
    """Parse lines like '>distance:123,456,...,' into (8,8) float array."""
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


def apply_orientation(Z):
    """
    If the plot appears flipped/rotated, change this function.
    Uncomment one of these lines according to what you see.
    """
    # Z = np.fliplr(Z)         # left-right
    # Z = np.flipud(Z)         # up-down
    # Z = np.rot90(Z, 1)       # 90° CCW
    # Z = np.rot90(Z, -1)      # 90° CW
    return Z


def update(frame):
    global surf

    # Read until we get a valid distance frame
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
            continue  # some other debug text

        # Treat "no target" as NaN
        arr[arr >= MAX_DIST] = np.nan

        # Map distance -> height: nearer = taller “mountain”
        Z = MAX_DIST - arr
        Z = apply_orientation(Z)

        # Clear and redraw surface
        ax.clear()

        surf = ax.plot_trisurf(
            X.flatten(),
            Y.flatten(),
            Z.flatten(),
            cmap=cmap,
            norm=norm,
            linewidth=0.5,
            antialiased=True,
        )

        ax.set_xlabel("X zone")
        ax.set_ylabel("Y zone")
        ax.set_zlabel("Height (inverted dist)")
        ax.set_xlim(1, 8)
        ax.set_ylim(1, 8)
        ax.set_zlim(0, MAX_DIST)
        ax.set_title("VL53L8CX 8×8 3D Distance Surface")

        return surf


ani = FuncAnimation(fig, update, interval=80)  # ~12.5 FPS
plt.show()

