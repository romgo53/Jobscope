from typing import Literal

from pydantic import BaseModel

type Seniority = Literal[
    "intern", "junior", "mid", "senior", "lead_plus", "unspecified"
]

type WorkMode = Literal["hybrid", "remote", "onsite", "unspecified"]

type RedFlagCat = Literal[
    "unpaid_work",
    "excessive_scope",
    "unrealistic_requirements",
    "pressure_culture",
    "vague_role",
]

type SalaryPeriod = Literal["year", "month", "day", "hour"]

type Education = Literal["bachelors", "masters", "phd"]


class Salary(BaseModel):
    min: int | None
    max: int | None
    currency: Literal["USD", "EUR", "GBP", "ILS"] | None
    period: SalaryPeriod | None


class RedFlag(BaseModel):
    category: RedFlagCat
    quote: str


class Posting(BaseModel):
    title: str
    company: str | None
    seniority: Seniority
    work_mode: WorkMode
    location_restriction: str | None
    required_skills: list[str]
    nice_to_have_skills: list[str]
    education: Education | None
    min_years: int | None
    salary: Salary | None
    salary_notes: str | None
    red_flags: list[RedFlag]
    summary: str
