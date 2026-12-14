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
EXTENDED_POSE = [
    (2, 300),
    (3, 400),
    (4, 207),
    (5, 500)
]

GRIPPER_CLOSED = [
    (10, 550)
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

mode = raw_input('Observation (1), Pickup (2), or Drop (3)? ').strip()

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

    print("Grasp completed")

elif mode == '3':
    # extend arm
    set_servos(pub, 2, EXTENDED_POSE)
    rospy.sleep(2.5)

    # let go
    set_servos(pub, 1, GRIPPER_OPEN)

    print("Object dropped")

elif mode == 'open':
    set_servos(pub, 2, GRIPPER_OPEN)

    print('Opened gripper')

elif mode == 'close':
    set_servos(pub, 2, GRIPPER_CLOSED)

    print('Closed gripper')

else:
    print('Input failed. Try again')
