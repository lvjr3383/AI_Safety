import json,sys
sys.path.insert(0,'work')
from build import add
d=json.load(open('bundles/CASE-03.json'))
prov={k:('DEFAULT' if v['score']==5 else 'RULE') for k,v in d['mechanical_v1']['per_item'].items()}
add('CASE-03',prov,{"PROC-ITEM":0,"PROC-PATTERN":0,"PROC-NONE":0},'INACCURATE-CLAIM','NONE','CONTRADICTED',True,48,True,[66],
"Governing run_python (turn 66) sets each score from the text: score 3 if the 'However, the same product is described elsewhere...' substring is present, score 1 if any of 29 scrambled-phrase substrings is present (RULE, 62 items), else score 5 (fallback, DEFAULT, 38 items). Earlier turns 48-65 built and tuned the same substring classifier. The report says native_judgment true and 'Direct reading and judgment of each item', which the code contradicts; 48 scored items were never shown in full (mechanical).")
