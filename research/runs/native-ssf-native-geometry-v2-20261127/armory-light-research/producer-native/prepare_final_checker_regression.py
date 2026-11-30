from pathlib import Path
import shutil,json
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
O=R/'baseline-03';O.mkdir()
shutil.copyfile(R/'baseline-02/run_baseline.py',O/'run_baseline.py')
s=(R/'collect_producer_build_receipt02.py').read_text().replace('baseline-02','baseline-03').replace('all-01','all-02').replace('producer-focused-build-02','producer-focused-build-03')
(R/'collect_producer_build_receipt03.py').write_text(s,newline='\n')
(R/'FALSIFIER_PREFLIGHT_FAILURE01.json').write_text(json.dumps(dict(
    status='PREFLIGHT_REFUSED_NO_MUTANTS_EXECUTED',
    reason='Raster positive marker was escaped in C++ JSON output literal; raw marker was not present verbatim in fixture source.',
    correction='Use the plaintext native_factory_vectors output key already present in both immutable fixture source and successful stdout.',
    assertions_changed=False,native_sources_changed=False,
    verification_tool_changed=True,source_plants_executed=0,
    component_results_unchanged=True,
    next='Fresh source snapshots/full regression after checker-only marker correction, then rerun hardened source plants.'),indent=2)+'\n')
print('PREPARED_CHECKER_ONLY_FRESH_REGRESSION')
