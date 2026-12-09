"""Companion controls for the interactive Gazebo pond demo."""

from PyQt5.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class DebrisPanel:
    def __init__(self, add_debris, max_count):
        self.app = QApplication([])
        self.window = QWidget()
        self.window.setWindowTitle("Pond Debris")
        self.window.setMinimumWidth(320)
        self.add_debris = add_debris

        self.count = QSpinBox()
        self.count.setRange(1, max_count)
        self.count.setValue(5)
        label = QLabel("&Objects to add")
        label.setBuddy(self.count)
        button = QPushButton("&Add")
        button.clicked.connect(self.add_batch)
        controls = QHBoxLayout()
        controls.addWidget(label)
        controls.addWidget(self.count, 1)
        controls.addWidget(button)

        self.feedback = QLabel()
        self.feedback.setWordWrap(True)
        self.status = QLabel("Waiting for Gazebo…")
        self.instruction = QLabel("Press Play in Gazebo to start collecting.")
        self.instruction.setWordWrap(True)
        layout = QVBoxLayout(self.window)
        layout.addLayout(controls)
        layout.addWidget(self.feedback)
        layout.addWidget(self.status)
        layout.addWidget(self.instruction)
        self.window.show()

    def process_events(self):
        self.app.processEvents()

    def add_batch(self):
        count = self.count.value()
        try:
            self.add_debris(count)
        except (RuntimeError, ValueError) as error:
            self.feedback.setText(str(error))
        else:
            unit = "object" if count == 1 else "objects"
            self.feedback.setText(f"Added {count} {unit}.")

    def update_status(self, paused, remaining, collected):
        self.instruction.setVisible(paused)
        self.status.setText(f"In pond  {remaining}    ·    Collected  {collected}")
