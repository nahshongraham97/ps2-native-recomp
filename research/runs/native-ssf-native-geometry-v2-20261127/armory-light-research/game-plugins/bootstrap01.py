from pathlib import Path
import json,hashlib,subprocess,shutil,time
R=Path(__file__).resolve().parent;Q=Path(r'D:\Codex\work\mkar-native-queue-completion-20261201')
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
assert shutil.disk_usage(R).free>=12*(1<<30)
t=(Q/'recheck_start01.py').read_text().replace('1765c5049d0da334e41ea6c71d31ad22ef2f2612','b84edeb826ac870069357a58f3927f55e90b1e14').replace('658e710acf4a75ed760232dfe14671f2e2365f7b','d6416852e108d78f0257a15604771e79b74f5ddf')
(R/'recheck_start01.py').write_text(t,encoding='utf-8',newline='\n')
print('D_SCRATCH_READY',str(R),flush=True)
