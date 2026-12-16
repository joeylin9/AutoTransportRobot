#!/usr/bin/env python

import rospy
from hiwonder_servo_msgs.msg import MultiRawIdPosDur, RawIdPosDur

ORIGIN_POSE = [
    (2, 665),
    (3, 41),
    (4, 207),
    (5, 500)
]

LAYING_POSE = [
    (2, 287),
    (3, 193),
    (4, 283),
    (5, 500)
]

STANDING_POSE = [
    (2, 350),
    (3, 193),
    (4, 283),
    (5, 500)
]

LAYING_EXTENDED_POSE = [
    (2, 300),
    (3, 400),
    (4, 207),
    (5, 500)
]

STANDING_EXTENDED_POSE = [
    (2, 330),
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

options = 'Options:\n(0) Origin Pose\n(1) Laying pickup\n(2) Standing pickup\n(3) Laying Drop\n(4) Standing Drop\n---------\nSelection: '
mode = raw_input(options).strip()

if mode  == '0':
    # Move arm to target pose
    set_servos(pub, 2, ORIGIN_POSE)
    rospy.sleep(2.5)

    set_servos(pub, 1, GRIPPER_OPEN)

    print('\nIn initial position')

elif mode == '1':
    # Move arm to target laying pose
    set_servos(pub, 2, LAYING_POSE)
    rospy.sleep(2.5)

    # Close gripper after reaching target
    set_servos(pub, 1, GRIPPER_CLOSED)
    rospy.sleep(1.5)

    # Move arm back to observation pose
    # set_servos(pub, 2, ORIGIN_POSE)

    print("\nGrasp completed")

elif mode == '2':
    # Move arm to target standing pose
    set_servos(pub, 2, STANDING_POSE)
    rospy.sleep(2.5)

    # Close gripper after reaching target
    set_servos(pub, 1, GRIPPER_CLOSED)
    rospy.sleep(1.5)

    # Move arm back to observation pose
    # set_servos(pub, 2, ORIGIN_POSE)

    print("\nGrasp completed")

elif mode == '3': # For laying drop: Extend arm + Open gripper
    # extend arm
    set_servos(pub, 2, LAYING_EXTENDED_POSE)
    rospy.sleep(2.5)

    # let go
    set_servos(pub, 1, GRIPPER_OPEN)

    print("\nObject dropped")

elif mode == '4': # For standing drop: Extend arm + Open gripper
    # extend arm
    set_servos(pub, 2, STANDING_EXTENDED_POSE)
    rospy.sleep(2.5)

    # let go
    set_servos(pub, 1, GRIPPER_OPEN)

    print("\nObject dropped")

elif mode == 'open':
    set_servos(pub, 2, GRIPPER_OPEN)

    print('\nOpened gripper')

elif mode == 'close':
    set_servos(pub, 2, GRIPPER_CLOSED)

    print('\nClosed gripper')

else:
    print('\nInput failed. Please try again.')
