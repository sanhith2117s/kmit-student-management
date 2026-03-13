import json
from django.http import HttpResponse, HttpRequest
from datetime import datetime

from latecomers.models import *
from server.utlis import Auth
from passes.utlis import get_local_date
from passes.utlis import roll_to_year
from server.api import api
from passes.models import Student
from latecomers.models import Latecomers

# -------------------------------
# Add / Scan Latecomer
# -------------------------------

@api.post("latecomers", auth=Auth(), response=Result)
def rem_latecomers(request: HttpRequest):
    body = json.loads(request.body)

    result = Result(success=True, msg="")

    if type(body) != list:
        try:
            roll = body["roll_no"]
            date = body["date"]

            # today's scan count
            todayCount = Latecomers.objects.filter(
                roll_no=roll,
                date=date
            ).count()

            # total late count
            lateCount = Latecomers.objects.filter(
                roll_no=roll
            ).count()

            # -------- LIMIT CHECK --------
            if lateCount >= 5:
                result.success = False
                result.msg = "Limit exceeded. Not allowed."
                return result

            # normal scanning
            if todayCount == 0:

                Latecomers.objects.create(
                    roll_no=roll,
                    date=date
                )

                result.msg = (
                    f"Scanned successfully.\n"
                    f"Student has been late for {lateCount} times earlier."
                )

            else:

                result.msg = (
                    f"Roll no already scanned today.\n"
                    f"Student has been late for {lateCount} times earlier."
                )

        except Exception:
            result.success = False
            result.msg = "Not able to scan. Please try again."

    else:
        # batch uploads
        for i in body:

            roll = i["roll_no"]

            lateCount = Latecomers.objects.filter(
                roll_no=roll
            ).count()

            if lateCount >= 5:
                continue

            Latecomers.objects.create(
                roll_no=i["roll_no"],
                date=i["date"]
            )

    return result


# -------------------------------
# Get Latecomers
# -------------------------------

@api.get("latecomers")
def latecomers(request, ret_type="json", frm=None, to=None, rollno=None):

    latecomers_qs = Latecomers.objects.all()

    if frm and to:
        from_stamp = datetime.strptime(frm, "%d-%m-%Y").timestamp()
        to_stamp = datetime.strptime(to, "%d-%m-%Y").timestamp()

        latecomers_qs = latecomers_qs.filter(
            date__range=[from_stamp, to_stamp]
        )

    if rollno:
        latecomers_qs = latecomers_qs.filter(
            roll_no=rollno
        )

    if latecomers_qs.count() == 0:
        return HttpResponse("No latecomers found.")

    # JSON
    if ret_type == "json":

        res = [i.json() for i in latecomers_qs]

        return HttpResponse(
            json.dumps(res),
            content_type="application/json"
        )

    # CSV
    if ret_type == "csv":

        res = ""

        for i in latecomers_qs:

            if res == "":
                res += (
                    str(list(i.json().keys()))
                    .strip("[]")
                    .replace("'", "")
                    + "\n"
                )

            res += (
                str(list(i.json().values()))
                .strip("[]")
                .replace("'", "")
                .replace(str(i.date), get_local_date(i.date))
                + "\n"
            )

        return HttpResponse(
            res,
            content_type="text/csv",
            headers={
                "Content-Disposition":
                f"attachment; filename=latecomers_{int(datetime.now().timestamp())}.csv"
            },
        )


# -------------------------------
# Get Roll by Admission No
# -------------------------------

@api.get("latecomers/hallticket")
def get_roll(request, admn=None):

    if admn:
        try:

            std = AStudent.objects.get(admn_no=admn)

            return {
                "success": True,
                "roll": str(std.hall_ticket_no)
            }

        except AStudent.DoesNotExist:

            return {
                "success": False,
                "msg": "Admission number not found"
            }

    return {
        "success": False,
        "msg": "No Admission number provided"
    }


# -------------------------------
# Reset Latecomers (Admin)
# -------------------------------

@api.post("/reset", auth=Auth())
def reset_latecomers(request, year: int):

    try:

        all_records = Latecomers.objects.all()

        deleted = 0

        for record in all_records:

            if roll_to_year(record.roll_no) == year:
                record.delete()
                deleted += 1

        return {
            "success": True,
            "msg": f"{deleted} records reset for year {year}"
        }

    except Exception as e:
        return {
            "success": False,
            "msg": str(e)
        }