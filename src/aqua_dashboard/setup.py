from setuptools import setup

package_name = "aqua_dashboard"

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
    description="Read-only operator dashboard and ROS bridge.",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        'console_scripts': [
            'dashboard = aqua_dashboard.server:main',
            'dashboard_bridge = aqua_dashboard.node:main',
        ],
    },
)
