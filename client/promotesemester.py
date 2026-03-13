
from PyQt5.QtWidgets import (
    QDialog,
    QTimeEdit,
    QDateEdit,
    QDialogButtonBox,
    QLayout,
    QComboBox,
    QLabel,
    QVBoxLayout,
    QMessageBox,
)
from PyQt5.QtGui import QCloseEvent
from PyQt5.QtCore import pyqtSignal, Qt

from datetime import datetime
from requests import get as urlget, post as urlpost, ConnectionError, Timeout

from srvrcfg import SERVERURL, headers, TIMEOUT


class SemPromoteDialog(QDialog):
    invalid = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.setWindowTitle("Promote the year:")

        self.SelectYear = QComboBox()
        self.SelectYear.addItems(["1st Year", "2nd Year", "3rd Year"])
        self.SelectYear.setCurrentIndex(-1)

        if parent:
            parent.setDisabled(True)
            self.setEnabled(True)

        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)

        buttonBox = QDialogButtonBox(QDialogButtonBox.Ok, self)
        buttonBox.button(QDialogButtonBox.Ok).setText("Promote")

        self.error = False

        self.startDate = QDateEdit()
        self.start = QTimeEdit()
        self.end = QTimeEdit()

        self.label = QLabel()
        self.label2 = QLabel()
        self.label3 = QLabel()

        layout = QVBoxLayout(self)

        self.label.setText("Select the Year:")
        layout.addWidget(self.label)

        self.SelectYear.currentIndexChanged.connect(self.getLunchTimeByYear)
        layout.addWidget(self.SelectYear)

        self.label2.setText("Select the Start Date:")
        layout.addWidget(self.label2)

        self.startDate.setCalendarPopup(True)
        self.startDate.setDate(datetime.today())
        layout.addWidget(self.startDate)

        self.layout().setSizeConstraint(QLayout.SetFixedSize)

        self.label3.setText("Update the Lunch Timings (if any):")
        layout.addWidget(self.label3)

        l1 = QLabel("From")
        l2 = QLabel("To")

        layout.addWidget(l1)
        layout.addWidget(self.start)
        layout.addWidget(l2)
        layout.addWidget(self.end)

        layout.addWidget(buttonBox)

        buttonBox.accepted.connect(self.promoteSemester)

    def promoteSemester(self):
        index = self.SelectYear.currentIndex()

        if index < 0:
            QMessageBox.warning(self, "Warning", "Please select a year")
            return

        year = index + 1

        payload = {
            "year": year,
            "start_date": self.startDate.date().toString("yyyy-MM-dd"),
            "opening_time": self.start.time().toString("HH:mm"),
            "closing_time": self.end.time().toString("HH:mm"),
        }

        try:
            res = urlpost(
                f"{SERVERURL}/promote_semester",
                headers=headers,
                json=payload,
                timeout=TIMEOUT,
            )
        except (ConnectionError, Timeout):
            QMessageBox.warning(self, "Error", "Connection Error!\nCheck connection and try again.")
            return

        if res.status_code == 200:
            QMessageBox.information(self, "Success", "Semester promoted successfully.")
            self.accept()
        else:
            QMessageBox.warning(self, "Error", f"Server error: {res.text}")

    def getLunchTimeByYear(self):
        index = self.SelectYear.currentIndex()

        if index < 0:
            QMessageBox.warning(self, "Warning", "Please select a year")
            return

        year = index + 1

        try:
            res = urlget(f"{SERVERURL}/get_timings_by_year?yr={year}", timeout=TIMEOUT)
            data = res.json()
        except (ConnectionError, Timeout):
            QMessageBox.warning(self, "Error", "Connection Error!\nCheck connection and try again.")
            self.reject()
            return

        if data == {}:
            data = {"opening_time": "12:00", "closing_time": "13:00"}

        startT = datetime.strptime(data["opening_time"], "%H:%M").time()
        endT = datetime.strptime(data["closing_time"], "%H:%M").time()

        self.start.setTime(startT)
        self.end.setTime(endT)

    def reject(self):
        if self.parent():
            self.parent().setEnabled(True)
        super().reject()

    def closeEvent(self, event: QCloseEvent):
        if self.parent():
            self.parent().setEnabled(True)
        super().closeEvent(event)
