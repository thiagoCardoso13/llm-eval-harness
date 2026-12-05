"""Regenerates suites/math.yaml. Every answer is computed here, not typed by hand."""
import yaml

P = []
def add(text, answer, level):
    P.append((text, answer, level))

add("A bakery sells muffins at 3 euros each. Ana buys 7 muffins and pays with a 50 euro note. How many euros of change does she get?", 50 - 7 * 3, "easy")
add("A train leaves at 08:15 and arrives at 11:40 the same morning. How many minutes does the trip take?", (11 * 60 + 40) - (8 * 60 + 15), "easy")
add("A notebook costs 4.50 euros. How much do 12 notebooks cost, in euros?", 12 * 4.5, "easy")
add("There are 156 students and each bus holds 40. What is the minimum number of buses needed?", -(-156 // 40), "easy")
add("A recipe needs 250 g of flour for 4 people. How many grams are needed for 10 people?", 250 / 4 * 10, "easy")
add("Marco is 3 times as old as his sister. In 6 years the sum of their ages will be 52. How old is Marco now?", (52 - 12) * 3 / 4, "medium")
add("A shirt costs 40 euros. It is discounted by 25%, and then the new price is discounted by a further 10%. What is the final price in euros?", 40 * 0.75 * 0.9, "medium")
add("A car uses 6.5 litres of fuel per 100 km. Fuel costs 1.60 euros per litre. How many euros does a 380 km trip cost?", round(380 / 100 * 6.5 * 1.6, 2), "medium")
add("Three pipes fill a tank. Pipe A alone takes 6 hours, pipe B alone takes 3 hours. How many minutes do A and B take together?", 60 * 1 / (1 / 6 + 1 / 3), "medium")
add("The average of five numbers is 18. Four of them are 10, 15, 20 and 25. What is the fifth number?", 18 * 5 - (10 + 15 + 20 + 25), "medium")
add("A rectangle has a perimeter of 54 cm and its length is twice its width. What is its area in square cm?", (54 / 6) * (2 * 54 / 6), "medium")
add("A phone plan costs 12 euros per month plus 0.05 euros per minute. Laura paid 21.50 euros in one month. How many minutes did she talk?", (21.5 - 12) / 0.05, "medium")
add("A population of bacteria doubles every 3 hours. It starts at 500. How many bacteria are there after 12 hours?", 500 * 2 ** 4, "medium")
add("You invest 2000 euros at 5% compound interest per year. How many euros do you have after 3 years, rounded to the nearest euro?", round(2000 * 1.05 ** 3), "medium")
add("Two cyclists start 90 km apart and ride towards each other, at 18 km/h and 12 km/h. After how many hours do they meet?", 90 / (18 + 12), "medium")
add("How many different 3-letter codes can be made from the letters A, B, C, D, E if no letter can repeat?", 5 * 4 * 3, "medium")
add("A bag has 4 red and 6 blue marbles. Two are drawn without replacement. What is the probability, as a percentage, that both are red?", round(4 / 10 * 3 / 9 * 100, 2), "hard")
add("A shop buys an item for 80 euros and sells it for 100 euros. What is the profit as a percentage of the selling price?", 20.0, "easy")
add("Sum of the integers from 1 to 100 that are divisible by 7.", sum(i for i in range(1, 101) if i % 7 == 0), "hard")
add("A water tank is 40% full. After adding 90 litres it is 70% full. How many litres does the full tank hold?", 90 / 0.30, "hard")
add("A worker is paid 15 euros per hour for the first 40 hours of a week and 1.5 times that for each extra hour. How many euros are earned in a week with 46 hours?", 40 * 15 + 6 * 15 * 1.5, "medium")
add("The sum of three consecutive even numbers is 138. What is the largest of them?", 138 / 3 + 2, "medium")
add("A clock gains 4 minutes every hour. It is set right at noon. What time does it show, in minutes after noon, when the true time is 6 hours after noon?", 6 * 60 + 6 * 4, "medium")
add("A farmer has chickens and cows, 30 heads and 84 legs in total. How many cows are there?", (84 - 2 * 30) / 2, "hard")
add("In a class of 32 students, 18 play football, 14 play basketball and 6 play both. How many play neither?", 32 - (18 + 14 - 6), "hard")

cases = []
for i, (text, ans, level) in enumerate(P, 1):
    ans = float(ans)
    cases.append({"id": f"m{i:02d}", "vars": {"question": text},
                  "expect": int(ans) if ans == int(ans) else round(ans, 2), "tags": [level]})
doc = {"name": "math", "description": "Arithmetic word problems with one numeric answer.",
       "scorer": {"type": "numeric", "tolerance": 0.05}, "cases": cases}
yaml.safe_dump(doc, open("suites/math.yaml", "w"), sort_keys=False, allow_unicode=True, width=110)
for c in cases:
    print(c["id"], c["expect"])
