"""Seal invocation plus delegated visibility and the bounded callback dependency.
Preserves preliminary receipts and preparation failures unchanged.
"""
from pathlib import Path
import hashlib,json,struct
D=Path(__file__).parent;BASE=D.parents[1];M=BASE/'mko-source';V=D.parent/'visibility';C=D/'callback31'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
pre=D/'INVOCATION_RECEIPT.json';fx=D/'FX_FIELD_REFERENCE_RECEIPT.json';callback=C/'CALLBACK31_RECEIPT.json';vis=V/'VISIBILITY_SOURCE_CONTRACT.json'
assert sha(pre)=='ae44fac269d1ca99e9fa10ead7d806c97f7b33749e5e43e91815282f6c3a498e'
assert sha(fx)=='90e07e90fdf092ac463b08f0897e02afd88004475aa989339476fec3913a1688'
assert sha(callback)=='72a5ea38b23bde4cddfa29770e372759b02dc573ad3e841558c6c572d235ea49'
assert sha(vis)=='936824bcd4e87d612d41eca67ad15c161ff98d96351a081261811dfd5cbf7b81'
iw=json.loads((D/'WORD_JOINS.json').read_bytes());cw=json.loads((C/'WORD_JOINS.json').read_bytes())
p=json.loads(pre.read_bytes());c=json.loads(callback.read_bytes())
assert iw['complete_bodies']==11 and iw['listed_words']==1241 and iw['missing_listed_delays']==0
assert cw['bodies_count']==10 and cw['listed_words']==984 and cw['missing_delays']==0
assert len(p['decoded_commands'])==47 and len(c['callback']['commands'])==5
b=(M/'armory.mko').read_bytes();assert hashlib.sha256(b).hexdigest()=='ef477b4b6b375d98f91cbded1dd67213cf7b7c866de16c2d754c74f4a0281c44'
assert b[34456:34460]==bytes(4) and b[34544:34548]==bytes(4)
summary=dict(status='SEALED_ARMORY_WALL_HIDER_INVOCATION_AND_CALLBACK31_SOURCE_PROOF',
    evidence={n:dict(path=str(path),sha256=sha(path)) for n,path in [('preliminary_invocation',pre),('mutable_field_obligations',fx),('visibility_task_and_transitions',vis),('callback31',callback),('invocation_words',D/'WORD_JOINS.json'),('callback_words',C/'WORD_JOINS.json')]},
    key_source_facts=[
        'AuthenticArmoryscene0field+64=ONEBASEDfunction30,not29. Initial151DC0readscalls216630/216460at1524FC/15250C/152518aftermoduleID5startupandearlier1520FCyield/resumption.',
        'All6authenticatedArmorysavedscenesretainmoduleID5,sceneID30andloaderconfigskipbit0;thesearesavedfieldobservations,notcalltraces.',
        'ID30has47commands/896Bplusmandatoryzero-returnwordat34456 (logicalexecutedspan900B). OriginalMKOReaderreports896Bcommands;zero-returnmarkerwasnottrimmedawayfromsourcecontrolflow.',
        'Visibilitytask8107iscreated/boundtosourceMKOcontext;callback14A890usesexternallyresolvedfollowtarget69EAF4. Floatcallbackreturnsareproved;genericwake/stopunitsremainunbound.',
        'LastID30commandregistersID31oncurrentrule;transitions14ABB0/14AD00invokeitwithstate0/1AFTERtheirvisibility/effectwrites.',
        'ID31is5commands/84Bpluszero-returnmarker4B. Exactop15EQthen292030NOTmeansnativeeffectdata44=state foractual0/1input.',
        'ExistingARMORY_ROCKS taskA010iscreatedbyinitialmoduleID5command02000158at20200beforeID30. Its+44gateonlysuppressesnewemission;existingparticleupdatescontinue.',
        'FourmutableBgndDataTablefieldtokensarepopulatedbyearlierID26andloadedintoB1/B2rules. Theyremainrequiredeffect/lifetimeobligations,notserializedzeroabsence.'
    ],
    source_counts=dict(invocation_complete_bodies=11,invocation_listed_words=1241,invocation_span_gaps=4,invocation_subset_words=58,
        callback_complete_bodies=10,callback_listed_words=984,callback_span_gaps=5,callback_subset_words=109,missing_listed_delays=0,
        note='Counts are perreceipt and include reused bodies; do notsumthemforuniqueownershiporcredit.'),
    native_target=dict(kind='latergeneratedtypednativefunction',invocation='TypedArmoryscene0initializerandwall-rule/taskownerbindingsinprovedsourceorder.',
        callback='Typedstatecallbacksetsnew-emission-suppressiononrequiredsame-livedArmoryrock-effectowner;knownabsence/expiryandunboundUnknownaredistinct.',
        excluded='No console VM/opcodeparser,sourcecontext/registermodel,fixedguestaddressmemoryorconsolestatemachineisproposed.'),
    remaining_limits=['Originalruntimecalltraceandexacttasktimingnotmeasured;nooriginalexecution.',
        'Followtarget/nativeplayerprovider69EAF4,clock/random/geometry/renderFXservicesandscheduler/lifetimeneedseparatebinding.',
        'All47typedcommandeffectsandrequiredFXownersmustbeadmittedbeforeclaimingcompletewall-controllerbehavior;callbackcannotbedropped.',
        'R14tableindex0needsvalidatedsource/currenttypedinput;table00fieldsretainopaqueeffecttokenswithnoprovenoriginalclasspointertype.',
        'SixsavedB1/B2renderbits4remainclear;diagnosticforcedvisibilityisconstructedandactualretaildrawqueue/wholegameacceptanceisOPEN.'],
    preserved_failures=['COMMAND_COUNT_PREPARATION_FAILURE.json','prove_wall_invocation.FAILED-COMMAND-COUNT.py'],
    superseded_gap='Onlyhistoricalmko-queuekey02actualID30entryreachabilitygapissuperseded;itsrawcommandandvisibilitylimitsremainunchanged.',
    original_executions=0,oracle_runs=0,model_calls=0,canonical_edits=0,native_credit_added=0,live_process_handles=[])
(D/'INVOCATION_FINAL_RECEIPT.json').write_text(json.dumps(summary,indent=2)+'\n')
files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(D.rglob('*')) if p.is_file() and p!=D/'MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_COMPLETE_BOUNDED_INVOCATION_RESEARCH',files=files),indent=2)+'\n')
print(json.dumps(dict(status=summary['status'],final_receipt_sha256=sha(D/'INVOCATION_FINAL_RECEIPT.json'),manifest_sha256=sha(D/'MANIFEST.json'),files=len(files))))
