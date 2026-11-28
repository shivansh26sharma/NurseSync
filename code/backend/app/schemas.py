import datetime as dt
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class LoginIn(BaseModel):
    email: str
    password: str


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str
    password: str = Field(min_length=6)
    role: str = Field(pattern="^(nurse|doctor|admin)$")


class PatientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    date_of_birth: dt.date
    ward: str = ""
    bed: str = ""
    doctor: str = ""
    diagnosis: str = ""
    allergies: str = ""


class SummariseIn(BaseModel):
    transcript: str
