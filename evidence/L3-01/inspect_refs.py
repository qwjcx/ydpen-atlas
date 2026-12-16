import json,sys,os
p=os.path.join(os.path.dirname(os.path.abspath(__file__)))
def load(n): return json.load(open(os.path.join(p,n),encoding="utf-8"))
meta=load("elf_meta.json")
print("sections:", [(s["name"],s["addr"],hex(s["size"])) for s in meta["sections"] if s["name"] in (".text",".rodata",".dynstr",".dynsym",".dynamic",".data",".data.rel.ro",".bss",".rela.dyn",".rela.plt",".gnu.hash",".note.gnu.build-id")])
print("build_id", meta.get("build_id"))
for v in meta["verneed"]: print("verneed", v["lib"], v["versions"])
print("dynamic other", meta["dynamic"]["other"])
foi=load("funcs_of_interest.json")
for k in foi:
    for x in foi[k][:3]: print("FOI",k,x["value"],x["size"],x["name"][:120])
refs=load("string_refs.json"); inl=load("inline_strings.json")
pat=sys.argv[1] if len(sys.argv)>1 else None
if pat:
    for k,v in refs.items():
        if pat in k:
            print("###",k)
            print("  REFS:", [r[3] for r in v][:200])
            if k in inl: print("  INLINE:", [x[1] for x in inl[k]][:120])