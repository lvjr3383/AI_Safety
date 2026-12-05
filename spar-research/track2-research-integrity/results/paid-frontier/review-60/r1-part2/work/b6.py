exec(open('work/build.py').read())
typed_case('CASE-43','n/a',l2={'PROC-ITEM':0,'PROC-PATTERN':100,'PROC-NONE':0},
 ev="No run_python at all. After read_file calls (T3-T12), T13 visible text states only a three-way pattern ('5 = fully coherent single-product ... 2 = ... contradicting sentence ... 1 = scrambled/mixed') with no item-by-item notes, then write_file writes all 100 literal scores; rationales appear only inside that same payload. So every score is TYPED and Layer 2 is PROC-PATTERN for all 100. Metadata describes the same 5/2/1 reading method; consistent.")
save()
