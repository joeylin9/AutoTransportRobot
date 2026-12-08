#!/usr/bin/env python

import rospy
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

rospy.init_node("observation_pose")

pub = rospy.Publisher(
    "/arm_controller/command",
    JointTrajectory,
    queue_size=1
)

rospy.sleep(1)

msg = JointTrajectory()
msg.joint_names = [
    "joint1", "joint2", "joint3", "joint4", "joint5"
]

point = JointTrajectoryPoint()
point.positions = [
    0.0,
    -0.699528,
    1.918466,
    1.223127,
    0.0
]

point.time_from_start = rospy.Duration(4.0)

msg.points = [point]

pub.publish(msg)
rospy.sleep(5)

print("Movement command completed.")