from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from typing import Final, Optional

from .models import Dog

WEIGHTS: Final[dict[str, int]] = {
    "energy": 25,
    "alone": 15,
    "experience": 15,
    "kids": 15,
    "pets": 10,
    "home": 10,
    "size": 5,
    "age": 5,
}

EARTH_RADIUS_KM: Final[float] = 6371.0


@dataclass
class Match:
    dog: Dog
    score: int
    distance_km: Optional[float]
    reasons: list[str]


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return the haversine distance between two points in km."""
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))


def closeness(a: int, b: int, spread: int) -> float:
    """Return 1.0 when a == b, going down to 0.0 when they are spread apart."""
    return max(0.0, 1 - abs(a - b) / spread)


def score_trait(trait: str, value: str, dog: Dog) -> tuple[float, str]:
    """
    Return how well the dog fits one answer as a number from 0 to 1,
    along with a short reason if it is a good fit.
    """
    if trait == "energy":
        fit = closeness(int(value), dog.energy, 4)
        return fit, "Matches your activity level" if fit >= 0.75 else ""

    if trait == "alone":
        hours = int(value)
        if dog.independence >= hours:
            return 1.0, "Okay with the hours you are away" if hours >= 3 else ""
        return closeness(hours, dog.independence, 4) * 0.6, ""

    if trait == "experience":
        level = int(value)
        if level >= dog.experience_needed:
            reason = "Good for a first time owner" if level == 1 else ""
            return 1.0, reason
        return 0.5 if dog.experience_needed - level == 1 else 0.0, ""

    if trait == "kids":
        if value == "no":
            return 1.0, ""
        return (1.0, "Good with kids") if dog.good_with_kids else (0.0, "")

    if trait == "pets":
        if value == "none":
            return 1.0, ""
        needs_dogs = value in {"dogs", "both"}
        needs_cats = value in {"cats", "both"}
        if (needs_dogs and not dog.good_with_dogs) or (
            needs_cats and not dog.good_with_cats
        ):
            return 0.0, ""
        return 1.0, "Gets along with your other pets"

    if trait == "home":
        if value == "yard":
            return 1.0, "Has the yard they need" if dog.needs_yard else ""
        if dog.needs_yard:
            return 0.0, ""
        if value == "apartment":
            if dog.size == "large" or dog.energy >= 4:
                return 0.4, ""
            return 1.0, "Suits apartment living"
        return 1.0, ""

    if trait == "size":
        if value == "any":
            return 1.0, ""
        return (1.0, f"{dog.get_size_display()} like you wanted") if value == dog.size else (0.3, "")

    if trait == "age":
        if value == "any":
            return 1.0, ""
        return (1.0, "") if value == dog.age_group else (0.4, "")

    return 0.0, ""


def score_dog(profile: dict[str, str], dog: Dog) -> tuple[int, list[str]]:
    """Return the match percentage for a dog and the reasons it fits."""
    earned = 0.0
    possible = 0
    reasons: list[str] = []

    for trait, weight in WEIGHTS.items():
        if trait not in profile:
            continue
        fit, reason = score_trait(trait, profile[trait], dog)
        earned += fit * weight
        possible += weight
        if reason:
            reasons.append(reason)

    if possible == 0:
        return 0, reasons
    return round(earned / possible * 100), reasons


def find_matches(
    profile: dict[str, str],
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    max_distance_km: Optional[int] = None,
) -> list[Match]:
    """
    Return every available dog ranked from best to worst match.

    Dogs with the same score are ordered by how close their shelter is.
    """
    matches: list[Match] = []
    has_location = latitude is not None and longitude is not None

    for dog in Dog.objects.filter(adopted=False).select_related("shelter"):
        dist = None
        if has_location:
            dist = distance_km(
                latitude, longitude, dog.shelter.latitude, dog.shelter.longitude
            )
            if max_distance_km and dist > max_distance_km:
                continue
        score, reasons = score_dog(profile, dog)
        matches.append(Match(dog, score, dist, reasons))

    matches.sort(key=lambda m: (-m.score, m.distance_km or 0, m.dog.name))
    return matches
