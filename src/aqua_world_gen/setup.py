from setuptools import setup

package_name = "aqua_world_gen"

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
    description="Seeded scenario placement and pond geometry compilation.",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        'console_scripts': [
            'geometry = aqua_world_gen.geometry_cli:main',
            'spawner = aqua_world_gen.spawner_node:main',
        ],
    },
)
