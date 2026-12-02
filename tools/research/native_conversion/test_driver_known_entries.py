from pathlib import Path
import ast,importlib.util,json,tempfile,unittest

W=Path(__file__).parent
spec=importlib.util.spec_from_file_location('driver_proposal',W/'driver.py');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
class GuardControls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=tempfile.gettempdir());self.root=Path(self.temp.name)
        self.run=self.root/'known';self.run.mkdir();self.valid=self.root/'validated';self.valid.mkdir()
        self.verifier=self.root/'verifier.py';self.verifier.write_text('existing verifier')
        self.ledger=self.root/'functions.csv';self.ledger.write_text('module,address,status\nSLUS,00100000,open\n')
        self.rows=self.run/'NONCATALOGUE_SOURCE_ENTRIES.jsonl';self.rows.write_text('constructed metadata only\n')
        self.report=dict(status='ALL_PINNED_AOT_MAP_ENTRIES_ACCOUNTED_NATIVE_COMPLETION_REFUSED',native_completion=False,native_credit_added=0,catalogue_denominator_unchanged=True,
                         open_obligations=['source label roles open'],all_nonzero_dispatch_entries=12,module_dispatch_counts={'main':10,'dynamic':2},
                         catalogue_dispatch_entries_covered_including_excluded=3,noncatalogue_static_dispatch_entries=7,existing_dynamic_reference_entries_separate={'dynamic':2},
                         inputs={str(self.ledger):d.sha(self.ledger)},outputs={str(self.rows):d.sha(self.rows)})
        self.publish()
    def tearDown(self):self.temp.cleanup()
    def publish(self):
        (self.run/'RUN_RECEIPT.json').write_text(json.dumps(self.report))
        self.checked=dict(status='SOURCE_LABEL_ACCOUNTING_AND_CONTROLS_PASS_NATIVE_COMPLETION_REFUSED',native_credit_added=0,input_report_sha256=d.sha(self.run/'RUN_RECEIPT.json'),producer_sha256=d.sha(self.verifier),records_verified=7)
        self.write_validation()
    def write_validation(self):(self.valid/'VALIDATION.json').write_text(json.dumps(self.checked))
    def check(self):return d.known_entry_accounting(self.run,self.valid,self.verifier)
    def test_valid_accounting_remains_refused(self):self.assertIs(self.check()['native_completion'],False)
    def test_missing_census(self):
        (self.run/'RUN_RECEIPT.json').unlink()
        with self.assertRaises(FileNotFoundError):self.check()
    def test_regenerated_ledger_is_not_exempted(self):
        self.ledger.write_text(self.ledger.read_text()+'SLUS,00100010,ported\n')
        with self.assertRaisesRegex(ValueError,'stale input/output'):self.check()
    def test_rows_changed_after_validation(self):
        self.rows.write_text('omitted records')
        with self.assertRaisesRegex(ValueError,'stale input/output'):self.check()
    def test_validation_for_wrong_report(self):
        self.checked['input_report_sha256']='0'*64;self.write_validation()
        with self.assertRaisesRegex(ValueError,'not joined'):self.check()
    def test_verifier_changed(self):
        self.verifier.write_text('different verifier')
        with self.assertRaisesRegex(ValueError,'not joined'):self.check()
    def test_label_count_does_not_close_native(self):
        self.report['native_completion']=True;self.publish()
        with self.assertRaisesRegex(ValueError,'cannot grant native completion'):self.check()
    def test_label_count_does_not_grant_credit(self):
        self.report['native_credit_added']=7;self.publish()
        with self.assertRaisesRegex(ValueError,'function credit'):self.check()
    def test_wrong_denominator(self):
        self.report['all_nonzero_dispatch_entries']=7;self.publish()
        with self.assertRaisesRegex(ValueError,'denominator mismatch'):self.check()
    def test_unverified_row_omission(self):
        self.checked['records_verified']=6;self.write_validation()
        with self.assertRaisesRegex(ValueError,'not joined'):self.check()
    def test_existing_steps_ordered_before_completion(self):
        text=(W/'driver.py').read_text();ast.parse(text)
        self.assertLess(text.index("('known_AOT_source_entry_accounting'"),text.index("('known_AOT_source_entry_validation'"))
        self.assertLess(text.index("('known_AOT_source_entry_validation'"),text.index("('native_completion_gate'"))
        self.assertIn("return 0 if args.accounting_only else 2",text)
if __name__=='__main__':unittest.main()
