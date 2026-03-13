from django.db import models


class Latecomers(models.Model):
    roll_no = models.CharField(max_length=11)
    date = models.IntegerField()

    def json(self):
        return {"roll_no": self.roll_no, "date": self.date}

    class Meta:
        db_table = "latecomers"

class AStudent(models.Model):
    admn_no = models.IntegerField()
    hall_ticket_no = models.CharField(max_length=11)
    
    class Meta:
        db_table = "latecomers_astudent"

class Year(models.Model):
    year = models.IntegerField()
    sem_start_date = models.IntegerField()

    def json(self):
        return {"year":self.year,"sem_start_date":self.sem_start_date}
    class Meta:
        db_table = "semester_dates"

from ninja import Schema
from typing import List


class Result(Schema):
    success: bool
    msg: str


class ReqLatecomers(Schema):
    roll_no: str
    date: str


class ReqLatecomersList(Schema):
    data: List[ReqLatecomers]


class ReqSemester(Schema):
    year:int
    sem_start_date:str

class ReqHallTicket(Schema):
    admn_no:int

