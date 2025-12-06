import serial
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib import cm
import re

class VL53L8CXPlotter:
    def __init__(self, port='/dev/ttyACM0', baudrate=115200):
        self.ser = serial.Serial(port, baudrate, timeout=1)
        self.grid_size = 8
        self.distances = np.zeros((self.grid_size, self.grid_size))
        
    def parse_distance_data(self, line):
        """Extract distance data from the sensor output"""
        if '>distance:' in line:
            # Extract comma-separated values
            match = re.search(r'>distance:(.*)', line)
            if match:
                data_str = match.group(1).strip()
                values = [int(x) for x in data_str.split(',') if x]
                
                if len(values) == self.grid_size * self.grid_size:
                    # Reshape to 8x8 grid
                    self.distances = np.array(values).reshape((self.grid_size, self.grid_size))
                    return True
        return False
    
    def read_frame(self):
        """Read one complete frame from sensor"""
        while True:
            line = self.ser.readline().decode('utf-8', errors='ignore').strip()
            if line and self.parse_distance_data(line):
                return self.distances
    
    def run_live_plot(self):
        """Display live updating 3D plot that stays open"""
        fig = plt.figure(figsize=(12, 9))
        ax = fig.add_subplot(111, projection='3d')
        
        # Create coordinate grids (static)
        x = np.arange(0, self.grid_size)
        y = np.arange(0, self.grid_size)
        X, Y = np.meshgrid(x, y)
        
        # Initial plot
        surf = None
        
        try:
            print("Starting to read sensor data...")
            frame_count = 0
            
            while True:
                distances = self.read_frame()
                frame_count += 1
                
                Z = distances
                
                # Define color ranges
                colors = np.zeros_like(Z, dtype=int)
                colors[Z < 20] = 0
                colors[(Z >= 20) & (Z < 40)] = 1
                colors[(Z >= 40) & (Z < 60)] = 2
                colors[(Z >= 60) & (Z < 80)] = 3
                colors[(Z >= 80) & (Z < 100)] = 4
                colors[Z >= 100] = 5
                
                # Color map
                cmap = cm.get_cmap('jet')
                colors_normalized = colors / 5.0
                
                # Clear previous plot
                ax.clear()
                
                # Plot surface
                surf = ax.plot_surface(X, Y, Z, facecolors=cmap(colors_normalized),
                                      shade=False, rstride=1, cstride=1)
                
                ax.set_xlabel('Column')
                ax.set_ylabel('Row')
                ax.set_zlabel('Distance (mm)')
                ax.set_title(f'VL53L8CX 8x8 Distance Sensor - Frame {frame_count}')
                ax.set_zlim(0, 3000)
                
                print(f"Frame {frame_count} - Min: {distances.min()}mm, Max: {distances.max()}mm")
                
                plt.pause(0.01)
                
        except KeyboardInterrupt:
            print("\nStopping...")
        finally:
            self.ser.close()

if __name__ == "__main__":
    # Adjust port and baudrate as needed
    plotter = VL53L8CXPlotter(port='/dev/ttyACM0', baudrate=115200)
    plotter.run_live_plot()
