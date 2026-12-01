"""Seal native motion business graph, arithmetic bounds and honest scope."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 old=json.loads((R/'MOTION_COMPARISON_RESULT.json').read_text());assert old['status']=='PASS'
 proposal=json.loads((R/'PORTABLE_MOTION_PROPOSAL.json').read_text())
 for key in ['header','source','test']:assert pin(proposal[key]['path'])==proposal[key]
 agents=(P/'AGENTS.md').read_text();start=agents.index('matching-source/native-data pilot');paragraph=agents[start:agents.index(';',start)+1]
 result=dict(status='NATIVE_MOTION_PROPOSAL_FROZEN_RETAINED_AOT_POLICY',
  provenance=[pin(P/'AGENTS.md'),pin(P/'research/decisions/DECISION_OWNER_CORRECTIONS_20261124.json'),pin(F/'AGENTS.md'),pin(F/'NATIVE_PORT_EXECUTION_CONTRACT.md'),pin(F/'ROADMAP.md')],
  matching_source_pilot_paragraph=paragraph,
  original_words=pin(R/'WORD_JOIN_RECEIPT.json'),reference=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),measured=pin(R/'MOTION_COMPARISON_RESULT.json'),portable=pin(R/'PORTABLE_MOTION_PROPOSAL.json'),
  abi=[
   dict(entry='00157F40',arguments='a0 destination,a1 scale pointer,a2 position pointer,f12 first X parameter,f13 second Z parameter,f14 third Y parameter',calls=['157F78/7C axisX mode0','157F90/94 axisZ mode1','157FA8/AC axisY mode1','157FB8/BC scale mode1','157FC8/CC translate mode2']),
   dict(entry='00158050',arguments='a0 matrix,a1 position,a2 mode0 at both particle placement callers',kind='8-byte tail thunk to1A0B30'),
   dict(entry='002927D0',arguments='a0 particle owner,a1 record index; saved record56B, matrix64B',parameters='named native fields replace source addresses/indexed records'),
   dict(entry='002923E0',arguments='a0 particle owner,a1 record index,a2 main-impact control',reference_projection='a2=0 excludes unbound main effects; removal threshold and particle math remain source-derived'),
   dict(entry='00292620',arguments='a0 requested count,a1 impact XYZ pointer',native_unit='one capacity-admitted fragment; owner preserves loop/count/capacity and requested7 effects')],
  business_graphs=[
   dict(name='primary',source='29213C..29221C',draws=6,order=['offset .6 =>X','offset .6 plus-14.25=>Z;Y7.125','offset10=>spinX','offset10=>spinZ','offset10=>spinY','nonnegative4.125 plus1.875=>uniformscale'],mode='flight',bounces=2,displacement_bits=['00000000','BB449BA6','00000000'],pose='placement_reset',owner_seventh_draw='292254/258 after append292228 and roundrobin292234/248; actual initial min0/max10; root owner responsibility'),
   dict(name='fragment',source='292620..2927C8',draws=8,order=['offset .5 plusimpactX','offset .05=>dx','nonnegative .1 plus .1=>dy','nonnegative .1 plus .15=>dz','offset20=>spinX','offset20=>spinZ','offset20=>spinY','nonnegative3 plus1=>uniformscale'],mode='flight',bounces=0,pose='placement_reset'),
   dict(name='flight',source='2927D0..292AAC',ordered=['position += displacement','all angles += old spin','first angle>=360 subtract360 once','SECOND SPIN>=360 subtract360 from second ANGLE once','THIRD SPIN>=360 subtract360 from THIRD SPIN once; third angle unchanged','X-Z-Y pose then final+0 position normalization','ifY<-.6 clampY; decrement bounce','after<=0 set falling and displacement(0,0,-.125),draw0','after>0 draw offset15 three spins then offset .4 and .2;dx/dz=(countAfter*offset)/3;dy*= -.3','otherwise dy-=.01'],source_created_bounce_domain=[0,1,2],after_positive_count=1,conditional_draws=5,dt_scaled=False),
   dict(name='falling',source='2923E0..292608',ordered=['position += displacement','X-Z-Y unchanged angles/scale; normalize signed zero position via final+0','Z<-21 removal event; equality retained'],draws=0,excluded='owner main-impact/effect/fragment and swap-removal side effects'),
   dict(name='timer',source='292090 emission timer block',program='remaining-current Session step;elapsed iff result<=0',draws=0),
   dict(name='impact height',source='2924E8..292508',program='one nonnegative .2 draw; captured base at+40 plus draw; orderbase-first',draws=1)],
  position_projection=dict(proof='1A04D0 clears rotation position+30/+34/+38; subsequent mode1 rotation composition has zero translation inputs and adds final+0 position. 1A0900 mode1 touches only9basis floats. 1A0B30 mode2 ADD(+0,input) preserves normal finite input and normalizes either signedzero to+0. 158050/1A0B30 mode0 stores input position bits verbatim.',source_pcs=['1A051C','1A0520','1A0524','1A048C..1A0498','1A098C..1A0A18','1A0C4C..1A0C7C','1A0BA0..1A0BB8'],basis='Not implemented or compared by this motion proposal; named required dependency.'),
  integer_bounds=[
   'Inputs are finite normal binary32 or either signedzero; nonzero subnormal and exponent255 refused before entropy where deterministic input validation applies.',
   'Field additions use24-bit significands, one guard bit, exponent gap0..253; gaps>25 take explicitzero branch, all executed right shifts0..25. Each25-bit aligned magnitude<2^25, sum<2^26. Nonzero cancellation normalization uses countl_zero only onnonzero25-bit magnitude, shift0..24; leftshift remains25-bit. Output exponent>=255 is refused; <=0 flushes signedzero under retained policy.',
   'Flight counterbefore is0..2; decrement gives-1..1, no signedoverflow. Fallingcounter admitted-1..0. Positive bounce onlycountAfter1; no generic integer conversion required.',
   'Reflected Y exact24x24 fixed-coefficient product minus1 is positive and<2^48, no unsignedunderflow; shifts23or24 only. Coefficient-.3 exponent125 makes output exponent<=253 for all admitted inputnormalexponents1..254; nonpositive result exponentflushes signedzero.',
   'Horizontal rebound specializes ordered countAfter1*offset/3. Corrected24-bit product uses a48-bit positiveproduct and shifts23. Division numerator after normalization<2^26, denominator3; nearest tie impossible with odddenominator. Quotient<=2^24 and renormalization branch safe. All conversion casts preserveboundednonnegativevalues.',
   'Native implementation uses fixed game field programs; no generic FP/ISA dispatcher, registerfile, opcode table, device, g_ram, CPU or original-state path. Python arithmetic templates are author-time expansion only.',
   'Post-draw arithmetic with arbitrary finite normal impact/base plus fixed boundedoffset cannot overflow: nearmaximum finite, smalloffset exponentgap>25; for small/midrange value finite boundremains farbelowmaximum. Reflected Y computedbeforeconditionalentropy. Known13 randompairs total under retainedpolicy.'
  ],
  comparison=dict(cases=525,rounding_modes=['nearest','downward','upward'],comparisons=1575,bit_mismatches=0,private_checks=176898,counts='Private unchanged adapters instrumented1next each; native consumption checked by next sharedstreamword, no fabricatedcounter.',portable_expected='sixLE32SHA256 streams, independentlyfrozenbeforecandidate outputs; fields21/record'),
  failure_history=['No motion compile/run failure in this bounded attempt. Earlier random-loader failure remains in separate sealed random-numeric01 history.','An intermediate chat message said545cases; corrected525beforecandidate; all receipts/logs contain525.'],
  limitations=['Physical EE equivalence OPEN; retained AOT arithmetic convention only.','No completed whole original function comparison: declared particle numeric projection uses source-proved position-only calleehooks.','Full transform basis, physics-independent effects, clock/scheduler and owner lifetime remain separate connected requirements.','No CodeWarrior match is claimed for any motion body by this receipt.','Portable test authored and pinned, not privately built; parent runs canonical compile/gates.','No original executable/oracle/game/model execution.'],
  files=[pin(R/x)for x in ['prepare_reference.py','author_motion_proposal.py','compare_motion.py','prepare_portable_motion_test.py']],canonical_edits=0,commits=0,ledger_credit=0)
 (R/'MOTION_NATIVE_DERIVATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(pin(R/'MOTION_NATIVE_DERIVATION.json')))
if __name__=='__main__':main()
