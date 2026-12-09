from setuptools import setup

package_name = "aqua_perception"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="AquaClean Team",
    maintainer_email="aquaclean@example.invalid",
    description="HSV and ONNX detection with lidar range fusion.",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        'console_scripts': [
            'perception_node = aqua_perception.node:main',
        ],
    },
)
