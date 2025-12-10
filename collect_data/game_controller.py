import threading
import pygame
import time
# our imports
from franka_robot import RobotInputs


def truncate_float(x, decimal_places=2):
    factor = 10**decimal_places
    return int(x * factor) / factor


class GameController(object):
    def __init__(self):
        # Initialize pygame and joystick
        pygame.init()
        pygame.joystick.init()
        
        # Find and initialize the first available joystick
        self.joystick = None
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            print(f"Joystick initialized: {self.joystick.get_name()}")
        else:
            raise Exception("No joystick found!")
        
        # Joystick state variables
        self.LeftJoystickY = 0.0
        self.LeftJoystickX = 0.0
        self.RightJoystickY = 0.0
        self.RightJoystickX = 0.0
        self.LeftTrigger = 0.0
        self.RightTrigger = 0.0
        self.LeftBumper = 0
        self.RightBumper = 0
        self.A = 0
        self.Square = 0
        self.Triangle = 0
        self.B = 0
        self.LeftThumb = 0
        self.RightThumb = 0
        self.Back = 0
        self.Start = 0
        self.HorizontalDPad = 0
        self.VerticalDPad = 0
        
        # Deadzone for joystick
        self.joystick_deadzone = 0.1
        
        # Start monitoring thread
        self._monitor_thread = threading.Thread(
            target=self._monitor_controller, args=()
        )
        self._monitor_thread.daemon = True
        self._monitor_thread.start()

    def _apply_deadzone(self, value):
        """Apply deadzone to joystick input"""
        return 0.0 if abs(value) < self.joystick_deadzone else value

    def _clip_value(self, value, min_val=-1.0, max_val=1.0):
        """Clip value to specified range"""
        return max(min(value, max_val), min_val)

    # def get_robot_inputs_from_controller(self):
    #     position_multiplier = 10.0 / 100.0
    #     angle_multiplier = 2.0
    #     left_x = truncate_float(self.LeftJoystickY) * position_multiplier
    #     left_y = truncate_float(self.LeftJoystickX) * position_multiplier
    #     right_z = -truncate_float(self.RightJoystickY) * position_multiplier

    #     roll = self.VerticalDPad
    #     pitch = self.HorizontalDPad
    #     pitch *= angle_multiplier
    #     roll *= angle_multiplier
    #     yaw_neg = self.LeftBumper * angle_multiplier
    #     yaw_pos = self.RightBumper * angle_multiplier
    #     yaw = yaw_pos - yaw_neg

    #     gripper = 1 if self.RightTrigger > 0.5 else -1 if self.LeftTrigger > 0.5 else 0

    #     square_btn = self.Square == 1
    #     triangle_btn = self.Triangle == 1
    #     # print(f"Left: {left_x:.2f}, {left_y:.2f}, Right Z: {right_z:.2f}, Roll: {roll:.2f}, Pitch: {pitch:.2f}, Yaw: {yaw:.2f}, Gripper: {gripper:.2f}, X: {square_btn}, Y: {triangle_btn}")
    #     return RobotInputs([left_x, left_y, right_z, roll, pitch, yaw, gripper], square_btn, triangle_btn)


    def get_robot_inputs_from_controller(self):
        # Scale factors to match joystick.py reference
        position_scale = 0.05  # This matches the 0.05 * action[] in joystick.py
        angle_scale = 0.1     # This matches the 0.05 * action[] in joystick.py
        
        # Apply scaling to position inputs (linear velocity)
        left_x = truncate_float(self.LeftJoystickY) * position_scale
        left_y = truncate_float(self.LeftJoystickX) * position_scale
        right_z = -truncate_float(self.RightJoystickY) * position_scale

        # Apply scaling to angular inputs (angular velocity)
        roll = self.HorizontalDPad * angle_scale
        pitch = self.VerticalDPad * angle_scale
        
        # Handle yaw from bumpers
        yaw_neg = self.LeftBumper * angle_scale
        yaw_pos = self.RightBumper * angle_scale
        yaw = yaw_pos - yaw_neg

        # Gripper control (keeping the trigger logic)
        gripper = 1 if self.RightTrigger > 0.5 else -1 if self.LeftTrigger > 0.5 else 0

        square_btn = self.Square == 1
        triangle_btn = self.Triangle == 1
        
        return RobotInputs([left_x, left_y, right_z, roll, pitch, yaw, gripper], square_btn, triangle_btn)




    def _monitor_controller(self):
        while True:
            try:
                pygame.event.pump()  # Allow Pygame to process events
                
                if self.joystick is None:
                    time.sleep(0.01)
                    continue
                
                # Read and process joystick axes
                if self.joystick.get_numaxes() >= 6:
                    # Left joystick
                    self.LeftJoystickX = self._apply_deadzone(
                        self._clip_value(self.joystick.get_axis(0))
                    )
                    self.LeftJoystickY = self._apply_deadzone(
                        self._clip_value(self.joystick.get_axis(1))
                    )
                    
                    # Right joystick
                    self.RightJoystickX = self._apply_deadzone(
                        self._clip_value(self.joystick.get_axis(3))
                    )
                    self.RightJoystickY = self._apply_deadzone(
                        self._clip_value(self.joystick.get_axis(4))
                    )
                    
                    # Triggers (if available as axes)
                    if self.joystick.get_numaxes() > 4:
                        # Left trigger (axis 2) - normalize from [-1, 1] to [0, 1]
                        left_trigger_raw = self.joystick.get_axis(2)
                        self.LeftTrigger = (left_trigger_raw + 1.0) / 2.0
                        
                        # Right trigger (axis 5) - normalize from [-1, 1] to [0, 1]
                        right_trigger_raw = self.joystick.get_axis(5)
                        self.RightTrigger = (right_trigger_raw + 1.0) / 2.0
                
                # Read buttons
                if self.joystick.get_numbuttons() > 0:
                    # Common button mappings (may vary by controller)
                    if self.joystick.get_numbuttons() > 0:
                        self.A = self.joystick.get_button(0)  # A/Cross
                    if self.joystick.get_numbuttons() > 1:
                        self.B = self.joystick.get_button(1)  # B/Circle
                    if self.joystick.get_numbuttons() > 2:
                        self.Square = self.joystick.get_button(2)  # X/Square
                    if self.joystick.get_numbuttons() > 3:
                        self.Triangle = self.joystick.get_button(3)  # Y/Triangle
                    if self.joystick.get_numbuttons() > 4:
                        self.LeftBumper = self.joystick.get_button(4)  # LB/L1
                    if self.joystick.get_numbuttons() > 5:
                        self.RightBumper = self.joystick.get_button(5)  # RB/R1
                    if self.joystick.get_numbuttons() > 6:
                        self.Back = self.joystick.get_button(6)  # Back/Select
                    if self.joystick.get_numbuttons() > 7:
                        self.Start = self.joystick.get_button(7)  # Start
                    if self.joystick.get_numbuttons() > 8:
                        self.LeftThumb = self.joystick.get_button(8)  # Left stick click
                    if self.joystick.get_numbuttons() > 9:
                        self.RightThumb = self.joystick.get_button(9)  # Right stick click
                
                # Read D-pad (hat)
                if self.joystick.get_numhats() > 0:
                    hat = self.joystick.get_hat(0)
                    self.HorizontalDPad = hat[0]  # -1 (left), 0 (center), 1 (right)
                    self.VerticalDPad = hat[1]   # -1 (down), 0 (center), 1 (up)
                
                time.sleep(0.01)  # Small delay to prevent excessive CPU usage
                
            except Exception as e:
                print(f"Error in controller monitoring: {e}")
                time.sleep(0.1)

    def __del__(self):
        """Cleanup pygame when the object is destroyed"""
        if hasattr(self, 'joystick') and self.joystick:
            pygame.quit()