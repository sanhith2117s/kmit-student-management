from datetime import date, datetime
from passes.models import LunchTiming, Logging 
from typing import Dict, Union
import pytz

from datetime import datetime

def roll_to_year(rollno):

    admission_year = int("20" + rollno[:2])
    current_year = datetime.now().year

    year = current_year - admission_year

    if year < 1:
        year = 1
    if year > 4:
        year = 4

    return year

def promoteSemester(year: int,semester: int) -> (int, int):
    # it returns the promoted year and semester for the given year and semester.
    #to update the year and semester of the students at the end of the academic semester.
    promoted_semester = semester + 1
    if promoted_semester > 2:
        promoted_semester = 1
        promoted_year = year + 1
    else:
        promoted_year = year
    return promoted_year, promoted_semester



def get_timings(today: datetime, year: int) -> Dict[str, datetime]:
    #it returns the opening and closing time for the given year in the format of datetime objects.
    timings = LunchTiming.objects.get(year=year)
    opening_arr = timings.opening_time.split(":")
    closing_arr = timings.closing_time.split(":")
    opening_time = today.replace(
        hour=int(opening_arr[0]), minute=int(opening_arr[1]), second=0, microsecond=0
    )
    closing_time = today.replace(
        hour=int(closing_arr[0]), minute=int(closing_arr[1]), second=0, microsecond=0
    )

    return {"open": opening_time, "close": closing_time}


def get_local_date(timestamp: int):
    #it returns the local date in the format "dd-mm-yyyy hh:mm" for the given unix timestamp
    resDate = ""
    if len(str(timestamp)) == 10:
        date = datetime.fromtimestamp(timestamp).astimezone(pytz.timezone("Asia/Kolkata"))
        resDate = date.strftime("%d-%m-%Y %H:%M")
    else :
        date = datetime.fromtimestamp(timestamp/int(10e5)).astimezone(pytz.timezone("Asia/Kolkata"))
        resDate = date.strftime("%d-%m-%Y %H:%M")
    return resDate


def log(roll_no: str) -> Union[int, None]:
    # it returns the last time the pass was scanned for the given user.
    """Logs the given roll no and gives the last time the pass was scanned for the given user.

    Args:
        roll_no (str): roll no to log the pass scanning

    Returns:
        int | None: unix time stamp of last time scanned
    """
    # print(datetime.fromtimestamp(datetime.today().timestamp()))
    last_logged = Logging.objects.filter(roll_no=roll_no).last()
    try:
        Logging.objects.create(time=datetime.today().timestamp(), roll_no=roll_no)
        if not last_logged:
            return None
        else:
            return last_logged.time
    except:
        return -1
