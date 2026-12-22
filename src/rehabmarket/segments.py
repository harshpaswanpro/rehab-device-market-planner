"""Decide which customer segment a facility belongs to, from its name and map tags."""

from __future__ import annotations

import re

# Order matters: a "Neuro Physiotherapy Clinic" is a physiotherapy customer first.
RULES: list[tuple[str, re.Pattern]] = [
    ("physiotherapy", re.compile(
        r"ph?[iy]s[iy]o[\s-]*th?[ei]r|physiotherap|\bphysio\b(?!log)|physical therap|physiocare|physio care")),
    ("rehabilitation", re.compile(r"\brehab|rehabilitat")),
    ("orthopaedic", re.compile(
        r"orthop|\bortho\b|\bbones?\b|\bjoints?\b|\bspine\b|\bspinal\b|arthroscop"
        r"|sports? (med|inj|clin)|sports medicine")),
    ("neurology", re.compile(r"\bneuro(?!t)|neurolog|neurosci|neurosurg|\bstroke\b")),
    ("multispeciality", re.compile(r"(multi|super)[\s-]*special")),
]

# Places that match a word above but would not use the device.
NOT_A_BUYER = re.compile(
    r"dental|dentist|denture|orthodont|\bteeth\b|\btooth\b|\bsmiles?\b|\bbraces\b"
    r"|veterinar|animal|\bpets?\b|pharmac|medical store|medicals?\b\s*$|chemist|\blabs?\b"
    r"|laborator|diagnostic|blood bank"
    r"|de-?addiction|addict|alcohol|nasha|drug rehab|psychiat|mental|buds? (special )?(school|rehab)"
    r"|\bbrc\b|pakal ?veedu"
    r"|psycho ?social|\bsociety\b|disabled|open stage|old age|palliative|paliative|rehabilitation colony|leprosy"
    r"|\beye\b|netralaya|ophthalm|vasan health|drug|counsel|skin|ayurved|homoeo|homeo|unani|kerala massage")

SKIP_TAGS = {"pharmacy", "dentist", "veterinary", "veterinary_pharmacy", "blood_bank", "laboratory",
             "blood_donation", "sample_collection", "optometrist", "hospice", "childcare"}


WHOLE_HOSPITAL = 4  # a place listing this many specialities is a general hospital, not a specialist


def match(text: str) -> str | None:
    return next((segment for segment, pattern in RULES if pattern.search(text)), None)


def classify(name: str | None, amenity: str | None, healthcare: str | None, speciality: str | None) -> str | None:
    """Return the segment, or None when the place is not a likely buyer.

    The name is trusted first. The speciality tag is used only when the name says nothing,
    and a long list of specialities means a multispeciality hospital.
    """
    name = (name or "").lower()
    healthcare = (healthcare or "").lower()
    specialities = [s.strip().replace("_", " ") for s in re.split(r"[;,]", (speciality or "").lower()) if s.strip()]
    if NOT_A_BUYER.search(name) or healthcare in SKIP_TAGS or (amenity or "").lower() in SKIP_TAGS:
        return None
    if healthcare == "physiotherapist":
        return "physiotherapy"
    if segment := match(name):
        return segment
    tagged = match(" ; ".join(specialities))
    if tagged and len(specialities) >= WHOLE_HOSPITAL:
        return "multispeciality"
    # A short list naming psychiatry or addiction care describes a different kind of clinic.
    return None if tagged and NOT_A_BUYER.search(" ; ".join(specialities)) else tagged
