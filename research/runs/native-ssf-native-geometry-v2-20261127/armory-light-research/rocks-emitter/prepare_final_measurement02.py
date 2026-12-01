from pathlib import Path
E=Path(__file__).resolve().parent
s=(E/'refresh_prototypes01.py').read_text().replace('baseline-01','baseline-02').replace('prototype-refresh-01','prototype-refresh-02')
(E/'refresh_prototypes02.py').write_text(s,newline='\n')
s=(E/'update_prototype_measurement01.py').read_text().replace('prototype-refresh-01','prototype-refresh-02')
(E/'update_prototype_measurement02.py').write_text(s,newline='\n')
s=(E/'run_validation02.py').read_text().replace('validation-01','validation-03')
(E/'run_validation04.py').write_text(s,newline='\n')
s=(E/'final_gates01.py').read_text().replace('validation-02','validation-03')
(E/'final_gates01.py').write_text(s,newline='\n')
s=(E/'closeout_records01.py').read_text().replace("validation='validation-02/RESULT.json'","validation='validation-03/RESULT.json'").replace("then freshvalidation02.","validation-02 then refused the stale broad two-prototype source measurement; freshbaseline/prototype measurement refresh retained bothfunctions and allgates, then freshvalidation03.")
(E/'closeout_records01.py').write_text(s,newline='\n')
print('prepared final baseline02/prototype02/validation03 measured chain')

