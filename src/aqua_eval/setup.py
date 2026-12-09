from setuptools import setup

package_name = "aqua_eval"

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
    description="Run recorder, seeded runner, metrics, and evidence plots.",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        'console_scripts': [
            'run_recorder = aqua_eval.recorder_node:main',
            'eval_runner = aqua_eval.runner:main',
            'eval_plots = aqua_eval.plots_real:main',
        ],
    },
)
