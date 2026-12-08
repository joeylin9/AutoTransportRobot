#!/usr/bin/env python

import sys
import rospy
import moveit_commander

OBSERVATION_POSE = {
    "joint1": 0.0,
    "joint2": -0.699528,
    "joint3": 1.918466,
    "joint4": 1.223127,
    "joint5": 0.0
}

moveit_commander.roscpp_initialize(sys.argv)
rospy.init_node("observation_pose")

arm = moveit_commander.MoveGroupCommander("arm")

arm.set_max_velocity_scaling_factor(0.2)
arm.set_max_acceleration_scaling_factor(0.2)
arm.set_joint_value_target(OBSERVATION_POSE)

success = arm.go(wait=True)
arm.stop()

if success:
    print("Observation pose reached!")
else:
    print("Movement failed!")

moveit_commander.roscpp_shutdown()