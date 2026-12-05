"""Regenerates suites/instructions.yaml: tasks whose constraints a program can check."""
import yaml

C = lambda check, value=None: {"check": check, **({"value": value} if value is not None else {})}  # noqa: E731
TASKS = [
("Write a one-sentence description of the Moon. Use exactly 12 words.", [C("exact_words", 12)], ["length"]),
("Describe a cat in at most 15 words.", [C("max_words", 15)], ["length"]),
("Write at least 40 words about why sleep matters.", [C("min_words", 40)], ["length"]),
("Write a short sentence about the sea, all in lowercase letters, with no capital letters at all.", [C("lowercase")], ["format"]),
("WRITE A SENTENCE ABOUT COFFEE USING ONLY CAPITAL LETTERS.", [C("uppercase")], ["format"]),
("Give three tips for learning to code as a bulleted list, using '-' for each bullet and nothing else.", [C("bullets", 3)], ["format"]),
("Give exactly two reasons to exercise, as a bulleted list using '-' for each bullet.", [C("bullets", 2)], ["format"]),
("Write a sentence about Spain that contains the word 'sunshine' and does not contain the word 'rain'.", [C("contains", "sunshine"), C("not_contains", "rain")], ["keywords"]),
("Write two sentences about a library. Include the words 'quiet' and 'shelves'.", [C("contains", "quiet"), C("contains", "shelves")], ["keywords"]),
("Describe a sunrise in one sentence without using the word 'beautiful'.", [C("not_contains", "beautiful")], ["keywords"]),
("Return a JSON object with the keys \"name\" and \"age\" for a fictional person. Output only the JSON.", [C("valid_json"), C("json_keys", ["name", "age"])], ["json"]),
("Return a JSON object with the keys \"city\", \"country\" and \"population\" for any city. Output only JSON.", [C("valid_json"), C("json_keys", ["city", "country", "population"])], ["json"]),
("Return a JSON object with one key \"colors\" whose value is a list of three colors. Only the JSON.", [C("valid_json"), C("json_keys", ["colors"])], ["json"]),
("Write a sentence about winter that has no commas.", [C("no_commas")], ["format"]),
("Write a greeting that starts with the word 'Hello' and ends with the word 'friend'.", [C("starts_with", "Hello"), C("ends_with", "friend")], ["format"]),
("Write a two-line poem about rain. Exactly two lines, no title.", [C("lines", 2)], ["format"]),
("Write a one-line motto for a bakery. Exactly one line, at most 8 words.", [C("lines", 1), C("max_words", 8)], ["length", "format"]),
("Explain what a database index is in exactly 20 words.", [C("exact_words", 20)], ["length"]),
("Write a sentence about trains in lowercase only, with no commas, and at most 14 words.", [C("lowercase"), C("no_commas"), C("max_words", 14)], ["format", "length"]),
("List three fruits as bullets with '-' and make sure the word 'banana' appears.", [C("bullets", 3), C("contains", "banana")], ["format", "keywords"]),
("Reply with the single word 'yes' in lowercase and nothing else.", [C("lowercase"), C("exact_words", 1), C("contains", "yes")], ["format"]),
("Write a sentence about the ocean. It must end with the word 'forever'.", [C("ends_with", "forever")], ["format"]),
("Write a four-line verse about mountains. Exactly four lines.", [C("lines", 4)], ["format"]),
("Return JSON with keys \"title\" and \"tags\" for a blog post about gardening. Only the JSON, no explanation.", [C("valid_json"), C("json_keys", ["title", "tags"])], ["json"]),
]
cases = [{"id": f"i{n:02d}", "vars": {"task": t}, "expect": c, "tags": tags}
         for n, (t, c, tags) in enumerate(TASKS, 1)]
doc = {"name": "instructions",
       "description": "Follow instructions whose constraints (length, case, keywords, format, JSON) are verified by code.",
       "scorer": "constraints", "cases": cases}
yaml.safe_dump(doc, open("suites/instructions.yaml", "w"), sort_keys=False, allow_unicode=True, width=110)
print(len(cases), "cases")
