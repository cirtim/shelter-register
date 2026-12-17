"""Shelter records and placement rules. IDs are local to one shelter."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import re


def clean(value, limit=60):
    value = value.strip()
    if not 1 <= len(value) <= limit:
        raise ValueError(f"Use 1 to {limit} characters.")
    return value


@dataclass(frozen=True)
class Animal:
    id: int
    name: str
    species: str
    months: int

    def label(self):
        return f"{self.name} · #{self.id:03}"

    def validate(self):
        clean(self.name)
        if self.species not in ("Dog", "Cat") or not 0 <= self.months <= 360:
            raise ValueError("Choose dog or cat and age 0–360 months.")


@dataclass(frozen=True)
class Applicant:
    id: int
    name: str
    email: str
    experience: bool

    def validate(self):
        clean(self.name)
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", clean(self.email, 100)):
            raise ValueError("Enter a valid email address.")

    def label(self):
        return f"{self.name} ({self.email})"


@dataclass(frozen=True)
class HealthCheck:
    animal: int
    cleared: bool
    note: str

    def validate(self):
        clean(self.note, 180)

    def status(self):
        return "Ready" if self.cleared else "On hold"


@dataclass(frozen=True)
class Application:
    id: int
    animal: int
    applicant: int
    status: str

    def pending(self):
        return self.status == "Pending"

    def require_pending(self):
        if not self.pending():
            raise ValueError("This request has already been decided.")


@dataclass(frozen=True)
class Adoption:
    animal: int
    request: int
    date: str

    def receipt(self):
        return f"Placement #{self.request} · {self.date}"

    def record(self):
        return self.animal, self.request, self.date


class PlacementRule(ABC):
    def __init__(self, animal, person, check):
        self.animal, self.person, self.check = animal, person, check

    @abstractmethod
    def reason(self): ...
    def verify(self):
        if not self.check or not self.check.cleared:
            raise ValueError("Record health clearance first.")
        if self.reason():
            raise ValueError(self.reason())


class StandardRule(PlacementRule):
    def reason(self):
        return ""

    @staticmethod
    def description():
        return "Standard placement"


class JuniorRule(PlacementRule):
    def reason(self):
        return (
            ""
            if self.person.experience
            else "Under six months requires prior pet care experience."
        )

    @staticmethod
    def description():
        return "Experienced carer required"


def rule_for(pet):
    return JuniorRule if pet.months < 6 else StandardRule
