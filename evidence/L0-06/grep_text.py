
import sys
p = sys.argv[1]; pat = sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv)>3 else 20
c=0
for line in open(p,'rb'):
    s=line.decode('utf-8',errors='replace').rstrip('\n')
    if pat.lower() in s.lower():
        print(s[:240]); c+=1
        if c>=n: break
print('shown', c)
