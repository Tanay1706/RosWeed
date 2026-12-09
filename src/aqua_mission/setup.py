from setuptools import setup

package_name = "aqua_mission"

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
    description="Mission FSM, collection controller, and resource ledger.",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        'console_scripts': [
            'mission_manager = aqua_mission.manager_node:main',
            'collection_controller = aqua_mission.collection_node:main',
            'fault_injector = aqua_mission.fault_injector_node:main',
        ],
    },
)
