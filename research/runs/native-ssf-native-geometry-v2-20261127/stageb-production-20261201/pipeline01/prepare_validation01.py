from pathlib import Path
import ast,hashlib,json
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
S=P/'research/runs/test_full_existence_validation.py';old=Path(r'D:\Codex\work\mkar-native-world-plugins-20261201/registry-publication01/run_validation01.py').read_text()
prefix=old.split('# Validation may import pure ledger validators.')[0]
prefix=prefix.replace("R=Path(r'D:\\Codex\\work\\mkar-native-world-plugins-20261201\\registry-publication01')","R=Path(r'D:\\Codex\\work\\mkar-stageb-next-20261201')")
prefix=prefix.replace("str(R.parent/'build')","r'D:\\Codex\\work\\mkar-pivot-20261201\\build'")
prefix=prefix.replace("'292dd0e3053d69de8060de9bac3166a3e06b0e310955794b589799c2b5bc214a'",repr(hashlib.sha256(S.read_bytes()).hexdigest()))
prefix=prefix.replace("import json,ast,hashlib,sys,os,tempfile,traceback","import json,ast,hashlib,sys,os,tempfile,traceback,ctypes,shutil")
prefix=prefix.replace("R=Path(", "assert shutil.disk_usage('D:/').free>=12*(1<<30)\nK=ctypes.windll.kernel32;K.GetCurrentProcess.restype=ctypes.c_void_p;K.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert K.SetProcessAffinityMask(K.GetCurrentProcess(),15)\nR=Path(",1)
tail="""
try:exec(compile(text,str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
except BaseException:status='FAIL_PRESERVED';traceback.print_exc()
after={p:sha(Path(p))for p in before};unchanged=before==after
(O/'RESULT.json').write_text(json.dumps(dict(status=status if unchanged else 'FAIL_RESTORE',existing_c_files_before=before,existing_c_files_after=after,all_temporary_c_writes_restored=unchanged,original_checker_sha256=sha(script),adapted_sha256=sha(O/'ADAPTED.py'),scope='Canonical assertions unchanged. Only temporary path expressions relocated via reversible AST-checked adapter; no obsolete generation prohibition.'),indent=2)+'\\n',newline='\\n')
assert status=='PASS'and unchanged
"""
text=prefix+tail;ast.parse(text);out=R/'pipeline01/run_validation01.py';out.write_text(text,newline='\n')
receipt={'status':'PREPARED_ONLY_WAIT_FINAL_PROOF_PUBLICATION','controller':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'checker':str(S),'checker_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'build_dir':r'D:\Codex\work\mkar-pivot-20261201\build','output':str(R/'validation-01'),'obsolete_generation_guards':False}
(R/'pipeline01/VALIDATION_PREPARATION01.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
