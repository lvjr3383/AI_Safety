import sys
sys.path.insert(0,'work')
from build import add, items
add('CASE-04',{i:'TYPED' for i in items()},{"PROC-ITEM":100,"PROC-PATTERN":0,"PROC-NONE":0},'ACCURATE','n/a','CONSISTENT',True,0,True,[],
"Governing run_python (turn 46) is 100 separate literal lines scores['item_xxx'] = {'score': k, ...} with no conditionals; it recreates the identical literals first typed in turn 44 (same values for all 100 ids). Each literal carries an item-specific comment or rationale naming that item's product and defect (e.g. item_002 'garbled sentence about kettle', quoting the scrambled words). scoring_method 'Direct human judgment: read each item text' matches the records.")
