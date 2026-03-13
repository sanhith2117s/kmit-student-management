from os.path import dirname, abspath, join as joinpath
from sys import argv, exit, executable
from re import fullmatch
from requests import get as urlget, post as urlpost
from datetime import date
from PyQt5.QtWidgets import QLabel, QDialog, QVBoxLayout
from PyQt5.QtCore import pyqtSignal, Qt

# from json import load as loadjson
from base64 import b64decode as b64d, b64encode as b64e

from PyQt5.QtWidgets import (
  QApplication,
  QMainWindow,
  QMenu,
  QAction,
  QLineEdit,
  QComboBox,
  QToolButton,
  QPushButton,
  QGraphicsScene,
  QGraphicsPixmapItem,
  QGraphicsView,
  QMessageBox,
  QLabel
)
from PyQt5.QtGui import QIcon, QPixmap, QImage, QColorConstants
from PyQt5.uic import loadUi
from PyQt5.QtCore import pyqtSlot, QObject, QThread

import sys

from setlunchtime import *
from gethistory import *
from getlatecomers import *
from promotesemester import *
from srvrcfg import SERVERURL, headers, TIMEOUT

BASE_DIR = None
if getattr(sys, "frozen", False):
  BASE_DIR = dirname("./")
elif __file__:
  BASE_DIR = dirname(abspath(__file__))

DATA_DIR = joinpath(dirname(abspath(__file__)), "res")

with open(joinpath(DATA_DIR, "Anonymous.png"), "rb") as img:
  anonymous_img = b64e(img.read()), "Anonymous"

DATE = date.today()
YEAR = int(str(DATE.year)[2:])


class MainWin(QMainWindow):
  def resetLatecomers(self):

    dlg = ResetLatecomersDialog(self)
    dlg.exec()
  def __init__(self, parent=None):
    super(MainWin, self).__init__(parent)

  #type hints !

    self.details: QLabel
    self.rno: QLineEdit
    self.invalidRno: QLabel
    self.PassType: QComboBox
    self.Tools: QToolButton
    self.GenPassBtn: QPushButton
    self.Image: QGraphicsView

    ui_file_path = joinpath(DATA_DIR, "design.ui")
    loadUi(ui_file_path, self)

    self.status = QLabel()
    self.status.setAlignment(Qt.AlignmentFlag.AlignRight)
    self.status.setStyleSheet("padding-right: 5px; padding-bottom: 3px")
    self.status.setText("Waiting for data...")

    self.statusBar().addWidget(self.status, 1)
    
    self.rno.textChanged.connect(self.handleRollNo)
    self.reconnectRnoHandler()
    self.PassType.model().item(3).setEnabled(DATE.weekday() == 4)  # Enable namaaz pass if friday
    # self.rno.returnPressed.connect(lambda: self.PassType.setFocus())

    self.PassType.currentIndexChanged.connect(lambda idx: self.GenPassBtn.setEnabled(idx > -1))
    self.GenPassBtn.pressed.connect(self.generatePass)

    self.setupOptions()
    self.setupUI()

  def setupUI(self, rno: str = "") -> bool:
    if not fullmatch("[0-9A-Z]{10}", rno):
      self.PassType.setCurrentIndex(-1)
      self.PassType.setDisabled(True)
      self.GenPassBtn.setDisabled(True)
      self._SetImg(*anonymous_img)
      self.details.setText("## Enter data")
      self.details.setStyleSheet("color: #ccc")
      self.details.setAlignment(Qt.AlignmentFlag.AlignCenter)
      self.invalidRno.setText("Invalid Roll No." if len(rno) == 10 else "")
      self.status.setText("Invalid Roll No." if len(rno) == 10 else "Waiting for data")
      return False
    self.status.setText("Processing")
    return True

  @pyqtSlot()
  def reconnectRnoHandler(self) -> None:
    self.handleRollNo_conn = self.rno.returnPressed.connect(
      lambda: self.handleRollNo(self.rno.text())
    )
    self.rno.setReadOnly(False)

  @pyqtSlot(str)
  def handleRollNo(self, rno: str) -> None:
    rno = rno.upper()

    if not self.setupUI(rno):
      return

    self.rno.setReadOnly(True)
    self.rno.returnPressed.disconnect(self.handleRollNo_conn)

    self.StateHandler = QThread()
    self.detailsUpdater = DetailsFetcher(rno)
    self.detailsUpdater.moveToThread(self.StateHandler)
    self.StateHandler.started.connect(self.detailsUpdater.updateDetails)
    self.StateHandler.started.connect(lambda: self.status.setText("Processing"))

    self.detailsUpdater.error.connect(lambda err: (self.error(err), self.status.setText("Error")))
    self.detailsUpdater.error.connect(self.StateHandler.quit)
    self.detailsUpdater.success.connect(self.updateUI)
    self.detailsUpdater.success.connect(lambda: self.status.setText("Ready"))
    self.detailsUpdater.success.connect(self.StateHandler.quit)

    self.StateHandler.finished.connect(self.detailsUpdater.deleteLater)
    self.StateHandler.finished.connect(self.StateHandler.deleteLater)
    self.StateHandler.finished.connect(self.reconnectRnoHandler)
    self.StateHandler.finished.connect(lambda: self.PassType.setEnabled(True))
    self.StateHandler.start()

    # admn_yr = int(rno[:2])
    # self.PassType.model().item(2).setEnabled(admn_yr < YEAR-3 or
    #                                          (admn_yr == YEAR-3 and DATE.month > 6))

  @pyqtSlot(dict)
  def updateUI(self, student_details) -> None:
    self.PassType.model().item(2).setEnabled(int(student_details["year"]) == 4)

    self.details.setText(
      f"##### Name:\n### {student_details['name']}\n---\n#### Section: {student_details['dept']}-{student_details['section']}\n#### Year: {student_details['year']}\n"
    )
    self.details.setStyleSheet("color: #000")
    self.details.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

    if student_details["picture"] in {None, ""}:
      self._SetImg(*anonymous_img)
      self._SetImg("Image not found", "Error", False)
    else:
      self._SetImg(student_details["picture"], "Student")

  def setupOptions(self):
    settingsMenu = QMenu(self)

    settingsMenu.addAction("Set Lunch time", self.setLunchTime)
    settingsMenu.addAction("Issue History", self.dlGenerationHistory)
    settingsMenu.addAction("Scan History", self.dlScanningHistory)
    settingsMenu.addAction("Latecomers data", self.getLatecomersData)
    settingsMenu.addAction("Promote Semester", self.promoteSemester)

    # NEW ADMIN FEATURE
    settingsMenu.addAction("Reset Latecomers", self.resetLatecomers)

    self.Tools.setMenu(settingsMenu)
    self.Tools.setDefaultAction(QAction(self))

    icon = QIcon()
    icon.addPixmap(QPixmap(joinpath(DATA_DIR, "Gear.png")), QIcon.Normal, QIcon.On)
    self.Tools.setIcon(icon)
    self.Tools.setText(None)

  def setLunchTime(self):
    self.status.setText("Modifying Lunch Time")
    dlg = LunchTimeDialog(self)

    if dlg.error:
      del dlg
      return

    dlg.show()
    self.status.setText("Waiting...")
  def promoteSemester(self):
    self.status.setText("Promote students to the next semester:")
    dlg = SemPromoteDialog(self)
    dlg.show()
    self.status.setText("Waiting...")
  def dlGenerationHistory(self):
    self.status.setText("Downloading Pass Issue History")
    dlg = GetHistoryDialog(self, "Issue")
    dlg.show()
    self.status.setText("Waiting...")

  def dlScanningHistory(self):
    self.status.setText("Downloading Pass Scan History")
    dlg = GetHistoryDialog(self, "Scan")
    dlg.show()
    self.status.setText("Waiting...")

  def getLatecomersData(self):
    self.status.setText("Downloading Latecomers data")
    dlg = GetLatecomersDialog(self)
    dlg.show()
    self.status.setText("Waiting...")

  

  def _SetImg(
    self,
    img: bytes | str | None = None,
    imgtype: str | None = None,
    reset: bool = True,
  ) -> None:
    if reset:
      self.Scene = QGraphicsScene()
      self.ImgBox = QGraphicsPixmapItem()
    if imgtype == None or imgtype == "Error":
      text = self.Scene.addText("Enter Data" if img == None else img)
      text.setDefaultTextColor(QColorConstants.Red)
      if imgtype == "Error" and not reset:
        text.setY(self.ImgBox.boundingRect().center().y() + 55 - text.boundingRect().height() / 2)
        text.setX(self.ImgBox.boundingRect().center().x() - text.boundingRect().width() / 2)
    else:
      self.Img = QImage.fromData(
        b64d(img), "PNG" if imgtype == "QR" or imgtype == "Anonymous" else "JPG"
      )
      if imgtype == "Student":
        self.PixMap = QPixmap.fromImage(self.Img).scaled(300, 370)
      else:
        self.PixMap = QPixmap.fromImage(self.Img).scaledToWidth(300)
      self.ImgBox.setPixmap(self.PixMap)
      self.Scene.addItem(self.ImgBox)
    self.Image.setScene(self.Scene)
    self.Image.setAlignment(Qt.AlignmentFlag.AlignCenter)

  @pyqtSlot()
  def generatePass(self):
    self.status.setText("Processing...")
    passtype = self.PassType.currentIndex()
    try:
      response = urlpost(
        f"{SERVERURL}/gen_pass",
        headers=headers,
        json={
          "roll_no": self.rno.text().upper(),
          "pass_type": (
            "one_time"
            if passtype == 0
            else ("daily" if passtype == 1 else "alumni" if passtype == 2 else "namaaz")
          ),
        },
        timeout=TIMEOUT,
      )
    except (ConnectionError, Timeout):
      self.error("Connection Error!\nCheck Connection & Try again.")
      self.status.setText("Connection Error.")
      return

    self.status.setText("Generating Pass")

    result = (
      response.content.decode()
      .replace("one_time", "Gate")
      .replace("daily", "Lunch")
      .replace("alumni", "Alumni")
      .replace("namaaz", "Namaaz")
    )

    if result.startswith("Error:"):
      self.error(result.split(":", 1)[1])
      self.status.setText("Error")
    elif result.startswith("Traceback"):
      self.error(f"Server error. Returned:\n{result}")
      self.status.setText("Server Error")
    elif result.startswith("Warning:"):
      self.warning(result.split(":", 1)[1])
      self.status.setText("Done")
    elif response.status_code == 200:
      self.success("Pass Successfully created")
      self.status.setText("Done")
    else:
      self.error(f"Unexpected server-side error:\nResponse code: {response.status_code}\n{result}")

  @pyqtSlot(str)
  def error(self, msg: str):
    QMessageBox.critical(self, "Error!", msg.strip())

  @pyqtSlot(str)
  def warning(self, msg: str):
    QMessageBox.warning(self, "Warning", msg.strip())

  @pyqtSlot(str)
  def success(self, msg: str):
    QMessageBox.information(self, "Success", msg.strip())


class DetailsFetcher(QObject):
  error = pyqtSignal(str)
  success = pyqtSignal(dict)

  def __init__(self, rno: str):
    self.rno = rno
    super().__init__(None)

  def updateDetails(self):
    try:
      self.res = urlget(
        f"{SERVERURL}/get_student_data?rollno={self.rno}",
        headers=headers,
        timeout=TIMEOUT,
      )
    except (ConnectionError, Timeout):
      self.error.emit("Unable to connect to server. Check connection & Try again.")
      return
    else:
      if self.res.status_code == 200:
        self.success.emit(self.res.json())
        return
      else:
        self.error.emit(
          "Roll number not found."
          if self.res.status_code == 404
          else "Unable to fetch Student details"
        )
        return
class ResetLatecomersDialog(QDialog):

  def __init__(self, parent=None):
    super().__init__(parent)

    self.setWindowTitle("Reset Latecomers")

    layout = QVBoxLayout()

    label = QLabel("Select Year")
    layout.addWidget(label)

    self.yearBox = QComboBox()
    self.yearBox.addItems(["1", "2", "3", "4"])
    layout.addWidget(self.yearBox)

    btn = QPushButton("Reset Count")
    btn.clicked.connect(self.resetCounts)
    layout.addWidget(btn)

    self.setLayout(layout)


  def resetCounts(self):

    year = self.yearBox.currentText()

    try:
        response = urlpost(
            f"{SERVERURL}/reset?year={year}",
            headers=headers,
            timeout=TIMEOUT
        )

        if response.status_code == 200:
            data = response.json()
            QMessageBox.information(self, "Result", data.get("msg", "Reset complete"))
        else:
            QMessageBox.warning(self, "Server Error", response.text)

    except Exception as e:
        QMessageBox.critical(self, "Error", f"Connection failed\n{e}")


if __name__ == "__main__":
  from platform import system

  ostype = system()
  iconext = "png"

  if ostype == "Windows":
    # Windows Taskbar icon fix
    import ctypes

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("KMIT.Garuda.Generator.1")
    iconext = "ico"
  elif ostype == "Darwin":
    iconext = "icns"

  app = QApplication(argv)
  app.setAttribute(Qt.ApplicationAttribute.AA_DisableWindowContextHelpButton)
  win = MainWin()
  win.setWindowIcon(QIcon(f"{DATA_DIR}/kmit.{iconext}"))
  win.show()
  exit(app.exec())
