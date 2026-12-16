import json,os
p=os.path.dirname(os.path.abspath(__file__))
m=json.load(open(os.path.join(p,"elf_meta.json"),encoding="utf-8"))
print("sha",m["sha256"],"size",m["size"])
print("elf",m["elf"])
print("phdrs",[(x["type"],x["offset"],x["vaddr"],x["filesz"],x["memsz"]) for x in m["phdrs"]])
print("sections",[(s["name"],s["addr"],hex(s["size"])) for s in m["sections"] if s["name"] in (".gnu.hash",".dynsym",".dynstr",".rela.dyn",".rela.plt",".plt",".text",".rodata",".data.rel.ro",".dynamic",".got",".data",".bss")])
print("needed",len(m["dynamic"]["needed"]),m["dynamic"]["needed"])
print("soname",m["dynamic"]["soname"],"rpath",m["dynamic"]["rpath"],"runpath",m["dynamic"]["runpath"])
print("dynsym",m["dynsym"])
print("verneed",[(v["lib"],len(v["versions"])) for v in m["verneed"]])

sz=[]
for f in os.listdir(p):
    fp=os.path.join(p,f)
    if os.path.isfile(fp): sz.append((os.path.getsize(fp),f))
print("files",len(sz),"total_kb",round(sum(s for s,_ in sz)/1024,1))
for s,f in sorted(sz,reverse=True)[:14]: print("  ",s,f)