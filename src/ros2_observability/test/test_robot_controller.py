import pytest
import rclpy
from geometry_msgs.msg import Twist
from ros2_observability.robot_controller import RobotController


@pytest.fixture(scope='module')
def controller():
    if not rclpy.ok():
        rclpy.init()
    node = RobotController()
    yield node
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


def make_twist(linear_x, angular_z):
    msg = Twist()
    msg.linear.x = linear_x
    msg.angular.z = angular_z
    return msg


def test_valid_command_is_accepted(controller):
    before = controller.errors
    controller.command_callback(make_twist(0.3, 0.1))
    assert controller.errors == before


@pytest.mark.parametrize('linear, angular', [
    (2.0, 0.0),
    (0.0, 3.0),
    (float('nan'), 0.0),
    (0.0, float('inf')),
    (-float('inf'), 0.0),
])
def test_invalid_command_is_rejected(controller, linear, angular):
    before = controller.errors
    controller.command_callback(make_twist(linear, angular))
    assert controller.errors == before + 1
