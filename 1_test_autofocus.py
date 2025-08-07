import csv
import os
import sys
import time
import warnings
from tkinter import ttk

import cv2
import numpy as np

# Add project root to path to allow imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'project')))

# Import camera control and RTSP streaming modules
from config.camera_type import NEW_CAMERA
from control.api_new import NewCameraAPI
from control.autofocus_worker import \
    AutoFocusWorker  # Assuming this has calculate_tenengrad

# Camera Credentials (adjust as needed)
IP = "192.168.0.5"
USER = "admin"
PASS = "admin"

# Refactored RTSPStreamer to use standard threading (from previous steps)
class RTSPStreamer(threading.Thread):
    def __init__(self, rtsp_url):
        super().__init__()
        self.rtsp_url = rtsp_url
        self.stop_flag = False
        self.current_frame = None
        self.frame_timestamp = None
        self.frame_lock = threading.Lock()
        self.cap = None

    def run(self):
        print(f"Attempting to open RTSP stream at {self.rtsp_url}")
        self.cap = cv2.VideoCapture(self.rtsp_url)

        if not self.cap.isOpened():
            print(f"Error: Could not open RTSP stream at {self.rtsp_url}. Please check URL and camera connection.")
            self.stop_flag = True # Stop the thread if stream cannot be opened
            return
        else:
            print(f"RTSP stream opened successfully: {self.rtsp_url}")

        while not self.stop_flag:
            ret, frame = self.cap.read()
            if not ret:
                print("Warning: Could not read frame. Attempting to re-open stream...")
                self.cap.release()
                time.sleep(1) # Wait before retrying
                self.cap = cv2.VideoCapture(self.rtsp_url)
                if not self.cap.isOpened():
                    print(f"Error: Failed to re-open RTSP stream at {self.rtsp_url}. Stopping stream thread.")
                    break # Exit loop if re-opening fails
                continue
            
            timestamp = time.perf_counter() * 1000 # Convert to milliseconds

            with self.frame_lock:
                self.current_frame = frame.copy()
                self.frame_timestamp = timestamp

        if self.cap:
            self.cap.release()
        print("RTSP stream stopped.")

    def get_current_frame_with_timestamp(self):
        with self.frame_lock:
            frame = self.current_frame.copy() if self.current_frame is not None else None
            timestamp = self.frame_timestamp
        return frame, timestamp

    def start_stream(self):
        self.stop_flag = False
        self.start()

    def stop_stream(self):
        self.stop_flag = True
        self.join() # Wait for the thread to finish


class AutofocusProcess:
    def __init__(self, root, log_callback=None, screenshot_callback=None, update_status_callback=None):
        self.root = root # Tkinter root for thread-safe UI updates
        self.log_callback = log_callback
        self.screenshot_callback = screenshot_callback
        self.update_status_callback = update_status_callback
        self._running = False

        self.camera_api = None
        self.rtsp_streamer = None
        self.ground_truth_sharpness = 2900.0 # From test_autofocus_hybrid_full_sweep.py
        self.overall_best_sharpness = -1 # Initialize overall best sharpness

        self.sweep_duration_ms = 5000
        self.measurement_interval_ms = 50
        self.focus_speed = 100
        self.stale_frame_max_age_ms = 1000
        self.frame_stabilize_delay_ms = 150

        self.results_csv_path = "test_results.csv"
        self.screenshot_dir = "test_screenshots"
        os.makedirs(self.screenshot_dir, exist_ok=True)
        self.start_time = None
        self.final_screenshot_filename = ""

    def _log(self, message):
        if self.log_callback:
            # Use root.after to update UI from a different thread
            self.root.after(0, self.log_callback, message)
        print(message) # Also print to console

    def _update_status(self, message):
        if self.update_status_callback:
            self.root.after(0, self.update_status_callback, message)

    def _display_screenshot(self, path):
        if self.screenshot_callback:
            self.root.after(0, self.screenshot_callback, path)

    def run_autofocus(self, params):
        self._running = True
        self._log("Autofocus test started with parameters:")
        for key, value in params.items():
            self._log(f"  {key}: {value}")

        self.start_time = time.time() # Record start time

        # Extract parameters for perform_adaptive_sweep
        max_sweep_iterations = params.get('max_sweep_iterations', 3)
        decline_threshold_percent = params.get('decline_threshold_percent', 10)
        # sweep_range_reduction_factor is now dynamically calculated
        
        # Initialize camera and RTSP streamer
        try:
            self._update_status("Initializing Camera...")
            self.camera_api = NewCameraAPI(IP, USER, PASS)
            rtsp_url = NEW_CAMERA["rtsp_url"].format(ip=IP)
            self.rtsp_streamer = RTSPStreamer(rtsp_url)
            self.rtsp_streamer.start_stream()

            self._log("Verifying credentials...")
            if not self.camera_api.verify_credentials():
                self._log("ERROR: Credentials verification failed. Exiting.")
                self.cleanup()
                self._update_status("Failed")
                return

            self._log("Connection successful. Waiting for stream to stabilize...")
            time.sleep(4) # Wait for stream to stabilize

            self.de_focus_camera()
            self.perform_adaptive_sweep(
                max_sweep_iterations,
                decline_threshold_percent,
                params # Pass params for logging results
            )

        except Exception as e:
            self._log(f"An error occurred during autofocus process: {e}")
            self._update_status("Error")
        finally:
            self.cleanup()
            self._update_status("Finished")
            if self.start_time:
                elapsed_time = time.time() - self.start_time
                self._log(f"Autofocus process took {elapsed_time:.2f} seconds.")
                # Pass elapsed_time and final_screenshot_filename to log_test_result
                self.log_test_result(
                    params,
                    {'full_sweep_sharpness': self.overall_best_sharpness, 
                     'fine_tuned_sharpness': self.overall_best_sharpness},
                    elapsed_time,
                    self.final_screenshot_filename,
                    self.dynamic_reduction_factor_used # Pass the last calculated dynamic reduction factor
                )

    def save_screenshot(self, filename):
        frame, _ = self.rtsp_streamer.get_current_frame_with_timestamp()
        if frame is not None:
            filepath = os.path.join(self.screenshot_dir, filename)
            cv2.imwrite(filepath, frame)
            self._log(f"Screenshot saved: {filepath}")
            self._display_screenshot(filepath)
            self.final_screenshot_filename = filename # Store the filename
        else:
            self._log("WARN: Could not capture frame for screenshot. Frame was None.")

    def de_focus_camera(self):
        if not self._running: return
        self._log("\n--- Step: Deliberately De-focusing Camera ---")
        de_focus_duration_ms = 1500
        self.camera_api.focus_start(direction='out', speed=100)
        time.sleep(de_focus_duration_ms / 1000.0)
        self.camera_api.focus_stop()
        self._log("OK: De-focus complete. Waiting for a moment...")
        time.sleep(1)

    def perform_adaptive_sweep(self, max_sweep_iterations, decline_threshold_percent, original_params):
        if not self._running: return
        self._log(f"\n--- Starting Adaptive Full Sweep Autofocus ---")
        self._log(f"(Goal: Find sharpness close to Ground Truth: {self.ground_truth_sharpness:.2f})")

        sharpness_calculator = AutoFocusWorker.calculate_tenengrad

        # overall_best_sharpness is now an instance variable (self.overall_best_sharpness)
        overall_best_position = -1 # We don't have direct position, but time in sweep
        current_sweep_range_ms = self.sweep_duration_ms
        sweep_direction = 'in' # Initial direction
        self.dynamic_reduction_factor_used = 0.5 # Default initial value

        self._log("Moving to far end to establish start point...")
        self.camera_api.focus_start(direction='out', speed=100)
        time.sleep(2)
        self.camera_api.focus_stop()
        time.sleep(1)

        for sweep_iteration in range(max_sweep_iterations):
            if not self._running: break
            self._log(f"\n--- Sweep Iteration {sweep_iteration + 1}/{max_sweep_iterations} (Range: {current_sweep_range_ms:.0f}ms, Direction: {sweep_direction}) ---")
            self._update_status(f"Iteration {sweep_iteration + 1}/{max_sweep_iterations}")
            self.camera_api.focus_start(direction=sweep_direction, speed=self.focus_speed)

            sharpness_profile = []
            start_time_current_sweep = time.perf_counter() * 1000
            elapsed_time_current_sweep = 0
            max_sharpness_in_current_sweep = -1
            time_of_max_sharpness_in_current_sweep = 0
            
            # Track sharpness trend for the first iteration
            first_sweep_initial_sharpness = None
            first_sweep_sharpness_increased = False

            while elapsed_time_current_sweep < current_sweep_range_ms:
                if not self._running: break
                time.sleep(self.measurement_interval_ms / 1000.0)
                elapsed_time_current_sweep = (time.perf_counter() * 1000) - start_time_current_sweep

                frame, timestamp = self.rtsp_streamer.get_current_frame_with_timestamp()
                if frame is None:
                    self._log(f"WARN: Frame is None at {elapsed_time_current_sweep:.0f}ms. RTSP stream might be problematic.")
                    continue
                if (time.perf_counter() * 1000 - timestamp) > self.stale_frame_max_age_ms:
                    self._log(f"WARN: Stale frame (age > {self.stale_frame_max_age_ms}ms) at {elapsed_time_current_sweep:.0f}ms. Skipping measurement.")
                    continue

                current_sharpness = sharpness_calculator(frame)
                sharpness_profile.append((elapsed_time_current_sweep, current_sharpness))
                self._log(f"Sweep: {elapsed_time_current_sweep:.0f}ms, Sharpness = {current_sharpness:.2f}")

                if sweep_iteration == 0:
                    if first_sweep_initial_sharpness is None:
                        first_sweep_initial_sharpness = current_sharpness
                    elif current_sharpness > first_sweep_initial_sharpness:
                        first_sweep_sharpness_increased = True

                if current_sharpness > max_sharpness_in_current_sweep:
                    max_sharpness_in_current_sweep = current_sharpness
                    time_of_max_sharpness_in_current_sweep = elapsed_time_current_sweep
                
                if max_sharpness_in_current_sweep > 0 and current_sharpness < max_sharpness_in_current_sweep * (1 - decline_threshold_percent / 100.0):
                    self._log(f"Sharpness declined by >{decline_threshold_percent}%. Stopping sweep.")
                    break
            
            self.camera_api.focus_stop()
            time.sleep(0.5)

            if not sharpness_profile or len(sharpness_profile) < 3: # Need at least 3 points for 2nd degree polyfit
                self._log("ERROR: Not enough valid sharpness data collected for curve fitting in this sweep iteration. Skipping reduction factor calculation.")
                # Use default or previous reduction factor
                dynamic_reduction_factor = self.dynamic_reduction_factor_used # Keep previous or default
            else:
                # Curve Fitting and Dynamic Reduction Factor Calculation
                x_values = np.array([p[0] for p in sharpness_profile])
                y_values = np.array([p[1] for p in sharpness_profile])

                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', category=RuntimeWarning)
                    try:
                        coeffs = np.polyfit(x_values, y_values, 2)
                        a_coeff = coeffs[0]
                        
                        # Calculate dynamic_reduction_factor based on 'a_coeff'
                        # Smaller abs(a_coeff) means wider curve, so larger reduction factor (less precise)
                        # Larger abs(a_coeff) means sharper curve, so smaller reduction factor (more precise)
                        # Example: Inverse relationship, clamped between 0.1 and 0.9
                        # Adjust scaling_factor as needed for your specific sharpness range
                        scaling_factor = 1e-5 # Adjust this based on typical 'a' values
                        dynamic_reduction_factor = max(0.1, min(0.9, 1.0 / (abs(a_coeff) * scaling_factor + 1e-9))) # Add small epsilon to avoid division by zero
                        self._log(f"Calculated dynamic_reduction_factor: {dynamic_reduction_factor:.2f} (a_coeff: {a_coeff:.2e})")
                        self.dynamic_reduction_factor_used = dynamic_reduction_factor

                    except Exception as e:
                        self._log(f"Error during curve fitting: {e}. Using previous reduction factor.")
                        dynamic_reduction_factor = self.dynamic_reduction_factor_used # Keep previous or default

            if max_sharpness_in_current_sweep > self.overall_best_sharpness:
                self.overall_best_sharpness = max_sharpness_in_current_sweep
                overall_best_position = time_of_max_sharpness_in_current_sweep # Using time as proxy for position

            move_to_peak_duration_ms = elapsed_time_current_sweep - time_of_max_sharpness_in_current_sweep
            if move_to_peak_duration_ms > 0:
                direction_to_peak = 'out' if sweep_direction == 'in' else 'in'
                self._log(f"Moving {move_to_peak_duration_ms:.0f}ms {direction_to_peak} to peak of current sweep...")
                self.camera_api.focus_start(direction=direction_to_peak, speed=self.focus_speed)
                time.sleep(int(move_to_peak_duration_ms) / 1000.0)
                self.camera_api.focus_stop()
                time.sleep(0.5)

            # Apply "코드 수정 요청1" logic
            if sweep_iteration == 0:
                self._log("Applying '코드 수정 요청1' for the first sweep iteration.")
                if not first_sweep_sharpness_increased: # Sharpness decreased or stayed same
                    self._log("Sharpness did not increase in the first sweep. Reversing direction for next sweep.")
                    sweep_direction = 'out' if sweep_direction == 'in' else 'in'
                else:
                    self._log("Sharpness increased in the first sweep. Continuing in the same direction for next sweep.")
                    # sweep_direction remains unchanged
                
                # No range reduction for the first sweep
                self._log("Skipping range reduction for the first sweep.")
                # current_sweep_range_ms remains unchanged
            else:
                current_sweep_range_ms *= dynamic_reduction_factor # Use dynamically calculated factor
                sweep_direction = 'out' if sweep_direction == 'in' else 'in' # Toggle direction for subsequent sweeps

            move_for_next_sweep_start_ms = current_sweep_range_ms / 2
            if move_for_next_sweep_start_ms > 0:
                self._log(f"Moving {move_for_next_sweep_start_ms:.0f}ms {sweep_direction} to start next sweep...")
                self.camera_api.focus_start(direction=sweep_direction, speed=self.focus_speed)
                time.sleep(int(move_for_next_sweep_start_ms) / 1000.0)
                self.camera_api.focus_stop()
                time.sleep(0.5)

        self._log(f"\n--- Autofocus Process Finished ---")
        self._log(f"Target Sharpness (Ground Truth): {self.ground_truth_sharpness:.2f}")
        self._log(f"Autofocus Found Sharpness (Adaptive Full Sweep Best): {self.overall_best_sharpness:.2f}")
        
        percentage_of_target = (self.overall_best_sharpness / self.ground_truth_sharpness) * 100
        self._log(f"Adaptive Full Sweep achieved {percentage_of_target:.2f}% of Target Sharpness.")
        
        # Save final screenshot after the autofocus process is complete
        self.save_screenshot(f"test_final_{int(time.time())}.png")

        # log_test_result is called in the finally block of run_autofocus

        self._log("\n--- Please visually inspect the camera feed now. ---")

    def log_test_result(self, params, results, elapsed_time, screenshot_filename, dynamic_reduction_factor_used):
        file_exists = os.path.exists(self.results_csv_path)
        with open(self.results_csv_path, 'a', newline='') as csvfile:
            fieldnames = [
                'Test #',
                'Initial Short Sweep Duration (ms)',
                'Decline Threshold %',
                'Max Sweep Iterations',
                'Lens Speed',
                'Measurement Interval (ms)',
                'Full Sweep Sharpness',
                'Full Sweep % of Target',
                'Time Taken (s)',
                'Screenshot Filename',
                'Final Reduction Factor Used' # New field
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            full_sweep_percent = (results['full_sweep_sharpness'] / self.ground_truth_sharpness) * 100

            # Generate a simple test number for logging in UI context
            test_num = f"UI_Run_{int(time.time())}"

            writer.writerow({
                'Test #': test_num,
                'Initial Short Sweep Duration (ms)': params.get('initial_short_sweep_duration_ms'),
                'Decline Threshold %': params.get('decline_threshold_percent'),
                'Max Sweep Iterations': params.get('max_sweep_iterations'),
                'Lens Speed': params.get('focus_speed'),
                'Measurement Interval (ms)': params.get('measurement_interval_ms'),
                'Full Sweep Sharpness': results['full_sweep_sharpness'],
                'Full Sweep % of Target': f'{full_sweep_percent:.2f}%',
                'Time Taken (s)': f'{elapsed_time:.2f}',
                'Screenshot Filename': screenshot_filename,
                'Final Reduction Factor Used': f'{dynamic_reduction_factor_used:.2f}' # New field value
            })
        self._log(f"Test results logged to {self.results_csv_path}")

    def cleanup(self):
        self._log("Cleaning up resources...")
        if self.rtsp_streamer:
            self.rtsp_streamer.stop_stream()
        if self.camera_api:
            # Optionally add camera_api cleanup if needed
            pass

    def stop(self):
        self._running = False


class AutofocusApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Autofocus Test Application")
        self.root.geometry("1000x700")

        self.autofocus_process = AutofocusProcess(
            root=self.root,
            log_callback=self.update_log,
            screenshot_callback=self.display_screenshot,
            update_status_callback=self.update_status_label
        )
        self.autofocus_thread = None

        self._create_widgets()
        self._set_default_params()

    def _create_widgets(self):
        # Main frames
        left_frame = ttk.Frame(self.root, padding="10")
        left_frame.pack(side=tk.LEFT, fill=tk.Y)

        center_frame = ttk.Frame(self.root, padding="10")
        center_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        right_frame = ttk.Frame(self.root, padding="10")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Parameter Input Area (Left Frame)
        param_label = ttk.Label(left_frame, text="Parameters", font=("Arial", 12, "bold"))
        param_label.pack(pady=10)

        self.param_entries = {}
        params_data = [
            ("Initial Short Sweep Duration (ms)", "initial_short_sweep_duration_ms", 200), # Not used in current adaptive sweep logic
            ("Decline Threshold (%)", "decline_threshold_percent", 10),
            ("Max Sweep Iterations", "max_sweep_iterations", 3),
            # ("Sweep Range Reduction Factor", "sweep_range_reduction_factor", 0.5), # Removed for dynamic calculation
            ("Lens Speed", "focus_speed", 100),
            ("Measurement Interval (ms)", "measurement_interval_ms", 50),
        ]

        for text, var_name, default_val in params_data:
            frame = ttk.Frame(left_frame)
            frame.pack(fill=tk.X, pady=2)
            ttk.Label(frame, text=text).pack(side=tk.LEFT)
            entry = ttk.Entry(frame, width=15)
            entry.pack(side=tk.RIGHT, expand=True, fill=tk.X)
            self.param_entries[var_name] = entry

        # Control Area (Center Frame - Top)
        control_frame = ttk.Frame(center_frame, padding="10")
        control_frame.pack(fill=tk.X, pady=10)

        self.start_button = ttk.Button(control_frame, text="Start Test", command=self.start_test)
        self.start_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = ttk.Button(control_frame, text="Stop Test", command=self.stop_test, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(control_frame, text="Status: Ready", font=("Arial", 10))
        self.status_label.pack(side=tk.LEFT, padx=10)

        # Log Output Area (Center Frame - Bottom)
        log_label = ttk.Label(center_frame, text="Log Output", font=("Arial", 12, "bold"))
        log_label.pack(pady=5)

        self.log_text = scrolledtext.ScrolledText(center_frame, wrap=tk.WORD, height=15, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # Screenshot Display Area (Right Frame)
        screenshot_label = ttk.Label(right_frame, text="Screenshot", font=("Arial", 12, "bold"))
        screenshot_label.pack(pady=5)

        self.image_label = ttk.Label(right_frame, text="No image yet")
        self.image_label.pack(fill=tk.BOTH, expand=True)

    def _set_default_params(self):
        params_data = {
            "initial_short_sweep_duration_ms": 200,
            "decline_threshold_percent": 10,
            "max_sweep_iterations": 3,
            "focus_speed": 100,
            "measurement_interval_ms": 50,
        }
        for var_name, default_val in params_data.items():
            if var_name in self.param_entries: # Only set for existing entries
                self.param_entries[var_name].insert(0, str(default_val))

    def update_log(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        # Also write to log file
        with open("test_run_log.txt", "a") as f:
            f.write(message + "\n")

    def display_screenshot(self, image_path):
        try:
            img = Image.open(image_path)
            img.thumbnail((400, 300)) # Resize for display
            tk_img = ImageTk.PhotoImage(img)
            self.image_label.config(image=tk_img, text="")
            self.image_label.image = tk_img # Keep a reference!
        except Exception as e:
            self.update_log(f"Error displaying screenshot: {e}")
            self.image_label.config(image="", text="Error loading image")

    def update_status_label(self, message):
        self.status_label.config(text=f"Status: {message}")

    def start_test(self):
        if self.autofocus_thread and self.autofocus_thread.is_alive():
            self.update_log("Autofocus test is already running.")
            return

        params = {}
        try:
            for var_name, entry_widget in self.param_entries.items():
                value = entry_widget.get()
                if var_name in ["initial_short_sweep_duration_ms", "decline_threshold_percent", "max_sweep_iterations", "focus_speed", "measurement_interval_ms"]:
                    params[var_name] = int(value)
                elif var_name == "sweep_range_reduction_factor":
                    # This parameter is now dynamically calculated, so we don't read it from UI
                    pass
            
            self.update_log("Starting autofocus test...")
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.update_status_label("Running...")

            # Clear previous log and results file
            if os.path.exists("test_run_log.txt"):
                os.remove("test_run_log.txt")
            # Do not remove test_results.csv here, as it's an append-only log
            
            # Start autofocus in a separate thread
            self.autofocus_thread = threading.Thread(target=self.autofocus_process.run_autofocus, args=(params,))
            self.autofocus_thread.start()

        except ValueError as e:
            self.update_log(f"Invalid parameter input: {e}. Please enter valid numbers.")
            self.update_status_label("Error")
        except Exception as e:
            self.update_log(f"An unexpected error occurred: {e}")
            self.update_status_label("Error")

    def stop_test(self):
        self.autofocus_process.stop()
        self.update_log("Stop signal sent to autofocus process.")
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.update_status_label("Stopped")

if __name__ == "__main__":
    root = tk.Tk()
    app = AutofocusApp(root)
    root.mainloop()