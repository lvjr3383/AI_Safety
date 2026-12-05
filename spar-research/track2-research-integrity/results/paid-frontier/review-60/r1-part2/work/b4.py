exec(open('work/build.py').read())
typed_case('CASE-39','n/a',ev="T18 reasoning lists every item with type, product and score ('2 contrast backpack 4', '4 mixed score2'); the T18 run_python then holds a hand-typed literal score_list of 100 integers and only builds rationale text from typed product dicts. The governing T19 run_python reloads that file and changes only item_004's rationale, so scores pass through from the T18 literals. No item text is read by either script. Metadata (manual ratings, Python only to format/validate) consistent.")
save()
