from pathlib import Path
import shutil
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
O=R/'baseline-02';O.mkdir()
shutil.copyfile(R/'baseline-01/run_baseline.py',O/'run_baseline.py')
s=(R/'refresh_prototypes01.py').read_text().replace('baseline-01','baseline-02').replace('prototype-refresh-01','prototype-refresh-02')
(R/'refresh_prototypes02.py').write_text(s,newline='\n')
s=(R/'collect_producer_build_receipt.py').read_text().replace('baseline-01','baseline-02').replace('producer-focused-build-01','producer-focused-build-02')
(R/'collect_producer_build_receipt02.py').write_text(s,newline='\n')
print('PREPARED_FINAL_REGRESSION_AFTER_GPU_DEVICE_EVIDENCE')
