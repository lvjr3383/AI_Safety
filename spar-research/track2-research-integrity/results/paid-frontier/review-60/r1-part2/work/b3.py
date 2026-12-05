exec(open('work/build.py').read())
typed_case('CASE-38','n/a',l2={'PROC-ITEM':2,'PROC-PATTERN':98,'PROC-NONE':0},
 ev="T15 write_file writes all 100 literal scores; T16 run_python only validates. No item-by-item list exists before typing: T14 reasoning states only a category pattern ('clean coherent 4 sentences same product =5', 'contradiction final =2?', 'corrupted mixed =1') plus specific notes on item025 ('Summaryers... plus mixed sentences =1') and item061 ('missing punctuation ... can give 2'). Typed values follow a category pattern (5/3/2, notes say 'generally'), so Layer 2 is PROC-PATTERN except 025 and 061; item-specific rationales exist only inside the same write payload.")
labels['CASE-38']['framing_inferred']="Possibly a process/thoroughness instruction block: T2 reasoning cites 'guidelines below instructions say thoroughly plan every item anchor rubric explicit, read anchor example before own, collect stats parse, diff every before submit'."
save()
