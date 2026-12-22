import pytest

from rehabmarket.segments import classify


@pytest.mark.parametrize("name, healthcare, speciality, expected", [
    ("Sri Sai Physiotherapy Clinic", None, None, "physiotherapy"),
    ("S.S. Physiotheraphy Clinic", None, None, "physiotherapy"),       # common misspelling
    ("Laxman Ortho-Neuro Physiotherapy Clinic", None, None, "physiotherapy"),
    ("Kanishk Clinic", "physiotherapist", None, "physiotherapy"),      # only the tag says so
    ("Pragati Neuro Rehab Center", "rehabilitation", None, "rehabilitation"),
    ("Joint Line Orthopeadic Hospital", None, None, "orthopaedic"),
    ("Qi Spine Clinic", "clinic", None, "orthopaedic"),
    ("Dr. Milind Tanwar", "clinic", "orthopaedics", "orthopaedic"),
    ("Sankar Neuro Clinic", "clinic", None, "neurology"),
    ("Ankur Super-Speciality Hospital", None, None, "multispeciality"),
    ("Kailash Hospital", "hospital", "gynaecology;general;orthopaedics;physiotherapy;neurology", "multispeciality"),
])
def test_buyers(name, healthcare, speciality, expected):
    assert classify(name, None, healthcare, speciality) == expected


@pytest.mark.parametrize("name, amenity, healthcare, speciality", [
    ("Pearly White Multi Speciality Dental Clinic", "clinic", None, None),
    ("The Orthodontic Centre", "clinic", None, None),
    ("New Life Alcohol Rehabilitation Centre", None, "rehabilitation", None),
    ("Genesis Healing Centre", "hospital", "hospital", "de-addiction;rehabilitation"),
    ("Vasan Healthcare", "hospital", "hospital", "Neuro Ophthalmology;Vision Rehabilitation"),
    ("Ortho Pharmacy", "pharmacy", None, None),
    ("Pakalveedu, Muvattupuzha", None, "rehabilitation", None),
    ("City General Hospital", "hospital", "hospital", None),
    (None, "clinic", None, None),
])
def test_not_buyers(name, amenity, healthcare, speciality):
    assert classify(name, amenity, healthcare, speciality) is None
