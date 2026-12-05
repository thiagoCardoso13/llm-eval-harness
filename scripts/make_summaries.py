"""Regenerates suites/summaries.yaml: open-ended answers graded by a judge model against a rubric."""
import yaml

S = [
("Cities across Europe are adding low-emission zones. In Madrid the zone cut nitrogen dioxide by about a fifth in its first year, but small shops inside it report fewer customers on weekdays. The council says traffic data from the second year will decide if the limits change.",
 "One or two sentences. States that the zone reduced pollution (about a fifth) AND that shops report fewer customers. Does not invent facts."),
("The library will close its main reading room for repairs from 3 March to 28 April. The children's section and the borrowing desk stay open, and study spaces move to the first floor. Members get two extra weeks on every loan during the closure.",
 "One or two sentences. Mentions the main reading room closes (dates or about two months) AND that other services stay open or study moves upstairs. No invented facts."),
("A new study followed 2,000 adults for five years. Those who walked at least 7,000 steps a day had a lower risk of heart disease than those who walked less, even after adjusting for age and smoking. The authors note that people who walk more may also be healthier in other ways the study could not measure.",
 "One or two sentences. States the finding (7,000 steps linked to lower heart disease risk) AND the caveat (other unmeasured factors / association, not proof). Does not claim walking causes the effect."),
("The startup raised 4 million euros to expand its delivery of reusable food containers to three more cities. Its founder said the company is not yet profitable and expects to break even in 2028. Investors include two regional funds and a restaurant group.",
 "One or two sentences. Mentions the 4 million raise and the expansion AND that it is not yet profitable (break-even expected 2028). Does not state it is profitable."),
("Heavy rain on Tuesday flooded two underpasses and delayed trains for about three hours. Emergency crews pumped out the water by evening and no injuries were reported. The weather service expects dry weather for the rest of the week.",
 "One or two sentences. Mentions the flooding and delays AND that no injuries were reported or that dry weather is expected. No invented facts."),
("The museum's new exhibition shows 120 photographs of fishing villages taken between 1950 and 1980. Entry is free on Sundays. A guided tour in English runs at noon, and the exhibition closes on 30 June.",
 "One or two sentences. Says what the exhibition is (photographs of fishing villages, 1950-1980) AND gives at least one practical fact (free Sundays, tour at noon, or closes 30 June). No invented facts."),
("The company will move to a four-day week for a six-month trial. Salaries stay the same and the support team will rotate so that customers are covered five days a week. Management will review productivity and staff surveys before deciding to keep the change.",
 "One or two sentences. States the four-day week trial with unchanged pay AND that the result will be reviewed before a decision. No invented facts."),
("A software update released on Monday fixes a bug that caused photos to appear upside down on some phones. It also adds a battery-saving mode. Users on older phones may need to restart twice for the update to finish installing.",
 "One or two sentences. Mentions the fix for upside-down photos AND the battery-saving mode or the double restart tip. No invented facts."),
("The town council approved a new bike lane along the river after a close vote of 7 to 6. Construction starts in September and will remove 40 parking spaces. Opponents plan to ask for a public consultation.",
 "One or two sentences. Mentions the bike lane approval (close vote) AND the cost to parking (40 spaces) or the opponents' consultation request. No invented facts."),
("Researchers trained a small model to predict electricity demand one day ahead. It beat the grid operator's own forecast on weekdays but did worse on public holidays, which were rare in the training data. The team plans to add holiday calendars next.",
 "One or two sentences. States it beat the operator on weekdays AND did worse on holidays (rare in training data). Does not claim it is better overall."),
]
cases = [{"id": f"s{i:02d}", "vars": {"text": t}, "expect": r, "tags": ["summary"]}
         for i, (t, r) in enumerate(S, 1)]
doc = {"name": "summaries",
       "description": "Summarise a short text faithfully; graded by a judge model against a per-case rubric.",
       "scorer": {"type": "llm_judge", "pass_at": 4}, "cases": cases}
yaml.safe_dump(doc, open("suites/summaries.yaml", "w"), sort_keys=False, allow_unicode=True, width=110)
print(len(cases), "cases")
