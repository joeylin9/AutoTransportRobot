#!/usr/bin/env python

import rospy
from hiwonder_servo_msgs.msg import MultiRawIdPosDur, RawIdPosDur

OBSERVATION_POSE = [
    (2, 665),
    (3, 41),
    (4, 207),
    (5, 500)
]
TARGET_POSE = [
    (10, 400),
    (2, 289),
    (3, 193),
    (4, 283),
    (5, 500)
]
GRIPPER_CLOSED = [
    (10, 450)
]
GRIPPER_OPEN = [
    (10, 400)
]

def set_servos(pub, duration, pos_s):
    msg = MultiRawIdPosDur(
        id_pos_dur_list=[
            RawIdPosDur(int(i), int(p), int(duration))
            for i, p in pos_s
        ]
    )
    pub.publish(msg)

rospy.init_node("target_pose")

pub = rospy.Publisher(
    "/servo_controllers/port_id_1/multi_id_pos_dur",
    MultiRawIdPosDur,
    queue_size=1
)

rospy.sleep(1)

if pub.get_num_connections() == 0:
    raise RuntimeError("No servo controller connected")

mode = raw_input('Observation Mode(1) or Pickup Mode(2)? ').strip()

if mode  == '1':
    # Move arm to target pose
    set_servos(pub, 2, OBSERVATION_POSE)
    rospy.sleep(2.5)

    set_servos(pub, 1, GRIPPER_OPEN)

    print('In observation mode')

elif mode == '2':
    # Move arm to target pose
    set_servos(pub, 2, TARGET_POSE)
    rospy.sleep(2.5)

    # Close gripper after reaching target
    set_servos(pub, 1, GRIPPER_CLOSED)
    rospy.sleep(1.5)

    # Move arm back to observation pose
    set_servos(pub, 2, OBSERVATION_POSE)
    rospy.sleep(2.5)

    print("Grasp completed.")