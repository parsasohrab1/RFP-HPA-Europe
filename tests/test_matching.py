from app.matching import rank_mentors, score_match


def test_matching_requires_opt_in_and_availability():
    mentors = [
        {"id": "1", "specialty": "Cardiology", "languages": ["English"], "opt_in": True, "availability": "available"},
        {"id": "2", "specialty": "Cardiology", "languages": ["English"], "opt_in": False, "availability": "available"},
        {"id": "3", "specialty": "Cardiology", "languages": ["English"], "opt_in": True, "availability": "busy"},
    ]
    result = rank_mentors({"specialty": "Cardiology", "languages": ["English"]}, mentors)
    assert [item["mentor_id"] for item in result] == ["1"]


def test_matching_is_case_insensitive_and_explains_score():
    request = {"specialty": "Ophthalmology", "languages": ["English"]}
    mentor = {"id": "M-1", "specialty": "ophthalmology", "languages": ["ENGLISH"],
              "opt_in": True, "availability": "AVAILABLE"}
    result = rank_mentors(request, [mentor])
    assert result[0]["score"] == 100
    assert result[0]["match_reasons"] == ["specialty_match", "language_overlap"]
    assert result[0]["requires_local_approval"] is True


def test_matching_tie_breaks_by_mentor_id_and_respects_limit():
    request = {"specialty": "Neurology", "languages": ["French"]}
    mentors = [
        {"id": "z", "specialty": "Other", "languages": [], "opt_in": True, "availability": "available"},
        {"id": "a", "specialty": "Other", "languages": [], "opt_in": True, "availability": "available"},
    ]
    assert [x["mentor_id"] for x in rank_mentors(request, mentors, limit=1)] == ["a"]


def test_score_requires_shared_language_and_exact_specialty():
    request = {"specialty": "Cardiology", "languages": ["English"]}
    mentor = {"specialty": "Neurology", "languages": ["German"], "opt_in": True, "availability": "available"}
    assert score_match(request, mentor) == 25
