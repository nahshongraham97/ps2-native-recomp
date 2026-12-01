from pathlib import Path
p=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation/tools/research/generate_ledgers.py');s=p.read_text()
old='''    with ps2_out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["module", "address", "symbol", "status", "verification_level", "evidence_path", "donor", "embedded_in", "notes", "legacy_verification_level", "transform_prototype_level"] + OWNERSHIP_FIELDS, lineterminator="\\n")
        w.writeheader()
        w.writerows(ps2_ledger)
'''
new='''    # CMake uses this catalogue as a code-generation dependency. Preserve its
    # timestamp when only proof paths or progress text changed, so refreshing
    # ledger evidence cannot invalidate identical compiled native units.
    import io
    output = io.StringIO(newline="")
    w = csv.DictWriter(output, fieldnames=["module", "address", "symbol", "status", "verification_level", "evidence_path", "donor", "embedded_in", "notes", "legacy_verification_level", "transform_prototype_level"] + OWNERSHIP_FIELDS, lineterminator="\\n")
    w.writeheader()
    w.writerows(ps2_ledger)
    ps2_bytes = output.getvalue().encode("utf-8")
    if not ps2_out.is_file() or ps2_out.read_bytes() != ps2_bytes:
        ps2_out.write_bytes(ps2_bytes)
'''
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s,encoding='utf-8',newline='\n');print('PARENT_CATALOGUE_WRITE_ONLY_WHEN_BYTES_CHANGE; NOT_YET_SYNCED_DURING_FORK_GATE_FREEZE')
