# ROS 2 as on the dog, to test onboard/joints.py against a pretend motor program. Never contacts the dog.
#   docker build -t hengbot-ros tests/ros && docker run --rm -v "$PWD":/repo:ro hengbot-ros
FROM ros:humble-ros-core
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends ros-humble-rmw-cyclonedds-cpp ros-humble-std-msgs procps
COPY motor.py check.py /t/
CMD ["bash", "-c", ". /opt/ros/humble/setup.bash; timeout 70 python3 /t/check.py"]
