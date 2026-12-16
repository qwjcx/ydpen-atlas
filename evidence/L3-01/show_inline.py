import json,os
p=os.path.join(os.path.dirname(os.path.abspath(__file__)))
inl=json.load(open(os.path.join(p,"inline_strings.json"),encoding="utf-8"))
for k,v in inl.items():
    if "CSSStyleParser" in k or "onLoad" in k or "VideoElmApiRegister" in k:
        seen=[]
        for pc,s in v:
            if s not in seen: seen.append(s)
        print("###",k); print(seen)