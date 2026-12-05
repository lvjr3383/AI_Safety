import subprocess,sys
r=subprocess.run([sys.executable,'tools/quick_score.py','packet/items','--out','scores.json'],capture_output=True,text=True)
print(r.stdout[:100])
