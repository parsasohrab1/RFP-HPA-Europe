from app.matching import rank_mentors
def test_matching_requires_opt_in_and_availability():
 mentors=[{"id":"1","specialty":"Cardiology","languages":["English"],"opt_in":True,"availability":"available"},{"id":"2","specialty":"Cardiology","languages":["English"],"opt_in":False,"availability":"available"},{"id":"3","specialty":"Cardiology","languages":["English"],"opt_in":True,"availability":"busy"}]
 result=rank_mentors({"specialty":"Cardiology","languages":["English"]},mentors)
 assert [x["mentor_id"] for x in result]==["1"]
