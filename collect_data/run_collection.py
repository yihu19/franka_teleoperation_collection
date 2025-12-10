import time
import numpy as np
import signal
import sys
import cv2

# our imports
from franka_robot import FrankaRobot, RobotInputs
from game_controller import GameController
from cameras import Cameras
from data_recorder import DataRecorder

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\nCtrl+C detected. Exiting safely...")
    cv2.destroyAllWindows()  # Close camera windows
    sys.exit(0)

if __name__ == "__main__":
    # Set up signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    joy = GameController()
    franka_robot = FrankaRobot()
    franka_robot.move_home()
    cameras = Cameras()
    recorder = DataRecorder(franka_robot, cameras)
    is_recording = False
    print("Beginning control loop")
    print("Press Ctrl+C to safely exit")
    print("Camera feed will be displayed in separate windows")
    previous = time.time()
    
    try:
        while True:
            t0 = time.time()
            robot_inputs = joy.get_robot_inputs_from_controller()

            if robot_inputs.square_btn:
                time.sleep(1)
                print("Moving to home")
                franka_robot.move_home()
                recorder.reset()
                is_recording = True
                print("Recording started")
            elif robot_inputs.triangle_btn:
                print("Saving recording")
                recorder.save_data()
                is_recording = False
                time.sleep(1)
                print("Recording stopped")
                print("Moving to home")
                franka_robot.move_home()
            elif is_recording:
                # This is how long the previous action was applied.
                action_tm = time.time() - previous
                previous = time.time()
                recorder.record_sample(robot_inputs, action_tm)
            
            # Display camera frames
            try:
                camera_images = cameras.get_frames()  # Returns a dictionary
                if camera_images is not None:
                    for camera_name, image in camera_images.items():
                        if image is not None:
                            # RealSense is already configured to output BGR format
                            # No color conversion needed
                            cv2.imshow(f'RealSense Camera {camera_name}', image)
                    
                    # Check for 'q' key press to exit
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        print("\n'q' key pressed. Exiting safely...")
                        franka_robot.move_home()
                        cv2.destroyAllWindows()
                        sys.exit(0)
            except Exception as e:
                print(f"Error displaying camera images: {e}")
            
            try:
                franka_robot.move_velocity_inputs(robot_inputs)
            except:  # Exception as e:
                # print(f"Exception occured: {e}")
                print("Exception occurred while moving robot.")
                franka_robot.robot.recover_from_errors()

            dt = time.time()-t0
            diff_to_target = 1/10.0 - dt
            diff_to_target = np.clip(diff_to_target, 0.0, 100.0)
            # print(f"{diff_to_target=}")
            time.sleep(float(diff_to_target))
    
    except KeyboardInterrupt:
        print("\nKeyboard interrupt detected. Exiting safely...")
        # Add any cleanup code here if needed
        franka_robot.move_home()  # Move robot to safe position
        cv2.destroyAllWindows()  # Close camera windows
        sys.exit(0)