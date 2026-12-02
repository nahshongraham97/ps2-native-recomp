"""Pinned native interface obligations; separate from EE/generated denominators.

Known requirement families do not establish a complete API/import/producer list.
An admitted typed API boundary may cover a proved SDK group without one host
function for each internal EE entry. Reference IOP/SIF closure is not admission.
"""
from __future__ import annotations
import importlib.util
from pathlib import Path
import re

REQUIREMENTS = {
    'IOP': ('IOP', 'Typed native game-service replacements; no native IOP CPU or fixed IOP memory model'),
    'SIF': ('SIF|RPC', 'Direct typed native producers/consumers and explicit errors; no general SIF/RPC emulation'),
    'files': ('host.file|filesystem|archive|asset', 'Native file/content identity, bounded formats, actual consumers and error/lifetime behavior'),
    'saves': ('save|profile|persistent', 'Native profile and persistent save/load semantics with actual game producers/consumers'),
    'input': ('input|keyboard|controller', 'Real physical input, native owners, source order and mode-specific consumers'),
    'audio': ('audio|sound|voice', 'Native output/mixing/codec owners preserving identity, timing, effects and source callback/error order'),
    'movie': ('movie|video', 'Native synchronized video/audio, skip/end handoff, ownership, errors and actual presentation consumers'),
    'GPU': ('GPU|graphics|render|OpenGL', 'Native queried graphics capabilities and real uploads/draws; no emulated GS/VRAM/device model'),
    'timing': ('timing|clock|schedule|frame', 'Native clocks/scheduling preserving retail observable order without console hardware clocks/limits'),
}

def collect(root: Path, parent: Path, inputs):
    contract = parent / 'NATIVE_PORT_EXECUTION_CONTRACT.md'
    text = inputs.text(contract)
    module_path = root / 'research/ledger/native_module_classification.json'
    modules = inputs.obj(module_path)['modules']
    audit_path = root / 'tools/research/audit_native_service_boundaries.py'
    declared = {}
    if audit_path.is_file():
        inputs.read(audit_path)
        spec = importlib.util.spec_from_file_location('native_conversion_service_source', audit_path)
        module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        declared = {row['service']: row for row in module.ROWS}
    rules = [
        'Original image/call/import/SDK-group identity and all required production producers and consumers',
        'Proved native 64-bit API, data ownership, pointer/scalar roles, aliases, effect ordering and lifetime',
        'Actual native implementation and production binding with named unsupported/error paths',
        'Independent normal/error/lifetime observations over the complete required boundary behavior',
        'No guest CPU/register/address space, PS2 device/transport model, compatibility fallback or console resource limit',
    ]
    obligations = []
    for service, (pattern, requirement) in REQUIREMENTS.items():
        refs = []
        for line, value in enumerate(text.splitlines(), 1):
            if re.search(pattern, value, re.I):
                refs.append(inputs.reference(contract, f'line={line}') | {'text': value.strip()})
        prior = declared.get(service) or declared.get('cards_and_saves' if service == 'saves' else service)
        prior_evidence = None
        if prior:
            files = []
            for field in ('native_files', 'legacy_files', 'existing_tests'):
                for relative in prior[field]:
                    path = root / relative
                    files.append({'role': field, 'relative_path': relative,
                                  'evidence': inputs.reference(path) if path.is_file() else None,
                                  'scope': 'Source inventory only; not admitted implementation/equivalence'})
            prior_evidence = {'declared_status': prior['native_status'], 'files': files,
                              'recorded_open_requirements': prior['open'],
                              'source': inputs.reference(audit_path)}
        obligations.append({'service_requirement': service, 'requirement': requirement,
            'status': 'OPEN_NATIVE_INTERFACE_AND_IMPLEMENTATION_PROOF_REQUIRED',
            'contract_evidence': refs, 'existing_bounded_service_inventory': prior_evidence,
            'proof_unit': 'source-bound native API boundary or proved SDK service group',
            'requires_one_host_function_per_SDK_internal': False,
            'required_admission_evidence': rules,
            'required_API_import_and_producer_inventory_completeness': 'OPEN',
            'required_interface_count': None, 'admitted_boundary_group_proofs': [],
            'native_complete': False, 'native_credit_added': 0})
    return {
        'scope': 'Known contract/service-boundary requirements only; no complete service/producer inventory claimed',
        'inventory_completeness': 'OPEN', 'all_required_producers_and_consumers_identified': False,
        'native_interface_closure': 'OPEN', 'full_native_closure': 0,
        'service_or_interface_total': None,
        'reference_oracle_IOP_SIF_closure': 'SEPARATE; never a substitute for native service admission',
        'completion_dispositions': ['proved native retail body', 'admitted native API boundary covering a proved SDK group'],
        'requires_one_host_function_per_SDK_internal': False,
        'declared_native_module_records': [
            {'name': row['name'], 'classification': row['classification'],
             'sources': row['sources'], 'evidence': inputs.reference(module_path, 'modules/' + row['name']),
             'scope': 'Recorded module classification; original ownership and interface closure remain separate'}
            for row in modules],
        'obligations': obligations,
    }
