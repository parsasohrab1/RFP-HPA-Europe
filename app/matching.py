"""Transparent, rule-based mentor matching. Not a clinical triage algorithm."""
def score_match(request, mentor):
 score=0
 if request.get("specialty","").casefold()==mentor.get("specialty","").casefold(): score+=50
 req_lang=set(x.casefold() for x in request.get("languages",[]))
 mentor_lang=set(x.casefold() for x in mentor.get("languages",[]))
 score+=25 if req_lang & mentor_lang else 0
 if mentor.get("opt_in") is True: score+=15
 if mentor.get("availability")=="available": score+=10
 return score

def rank_mentors(request, mentors):
 eligible=[m for m in mentors if m.get("opt_in") is True and m.get("availability")=="available"]
 return sorted([{"mentor_id":m["id"],"score":score_match(request,m)} for m in eligible],
               key=lambda x:(-x["score"],x["mentor_id"]))
