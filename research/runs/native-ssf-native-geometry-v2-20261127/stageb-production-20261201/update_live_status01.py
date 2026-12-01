from pathlib import Path
import json
p=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');f=p/'external/forks/ps2-native-recomp';n=len(json.loads((p/'research/ledger/aot_coverage_inventory.json').read_bytes())['memory_abi_transform']['functions'])
for root in(p,f):
 for name in('AGENTS.md','README.md','TASK_BOARD.md','PORT_STATUS.md','ROADMAP.md'):
  path=root/name;t=path.read_text()
  t=t.replace('Recorded baseline: 585 transformed and 236 native credited; counts change only through verified receipts and bounded ledger generation.',f'Current generated ledger: {n} transformed and 236 native credited, from strict receipts and bounded ledger generation. The fresh full baseline is running before publication.')
  if name=='AGENTS.md':
   t=t.replace('the ledger records20 verified owners,2 transformed and236 credited native after withdrawing two false legacy raster bindings',f'the generated ledger records20 verified owners,{n} transformed and236 credited native after withdrawing two false legacy raster bindings')
  path.write_text(t,encoding='utf-8',newline='\n')
print('LIVE_STATUS_RECONCILED_FROM_INVENTORY',n)
