from pathlib import Path
old=Path(r'D:\Codex\work\mkar-material-light-20261130\collect_armory_build_receipt.py')
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
s=old.read_text()
s=s.replace(r"D:\Codex\work\mkar-material-light-20261130",str(R))
s=s.replace("armory-focused-build-01","producer-focused-build-01")
s=s.replace("all-02","all-01").replace("baseline-03","baseline-01")
s=s.replace("r/'PLANTS.json'","r/'PRODUCER_PLANTS.json'")
before="for p in [b/'CMakeCache.txt',b/'build.ninja',b/'compile_commands.json',ninja]:artifact(p)"
after=before+"\nartifact(r/'gpu-content01/armory.lit')\n"
assert s.count(before)==1
s=s.replace(before,after)
(R/'collect_producer_build_receipt.py').write_text(s,newline='\n')
compile(s,str(R/'collect_producer_build_receipt.py'),'exec')
print('PREPARED_FOCUSED_RECEIPT_COLLECTOR_NOT_RUN')
