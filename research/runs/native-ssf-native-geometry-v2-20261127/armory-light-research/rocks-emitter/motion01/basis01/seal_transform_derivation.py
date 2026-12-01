"""Seal source chain, bounded native business program and all-entropy angle proof."""
from pathlib import Path
from fractions import Fraction as Q
import hashlib,json,struct
R=Path(__file__).resolve().parent;M=R.parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
def pin(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def exact(w):
 sign=-1 if w>>31 else 1;e=(w>>23)&255;m=w&0x7fffff
 if not e:assert not m;return Q(0)
 assert e!=255;return sign*Q(m|0x800000)*Q(2)**(int(e)-150)
def bound(label,lhs,op,rhs):
 assert {'<':lhs<rhs,'<=':lhs<=rhs,'>':lhs>rhs,'>=':lhs>=rhs}[op]
 return dict(label=label,left=str(lhs),comparison=op,right=str(rhs),verified_exact_rational=True)
def main():
 portable=json.loads((R/'PORTABLE_TRANSFORM_PROPOSAL.json').read_text());measured=json.loads((R/'TRANSFORM_COMPARISON_RESULT.json').read_text());assert measured['status']=='PASS'
 for k in ['source','header','test']:assert pin(portable[k]['path'])==portable[k]
 numeric=Path(r'D:\Codex\work\mkar-armory-rocks-native-20261130\random-numeric01')
 random_raw=numeric/'reference-outputs.private.bin';random_receipt=json.loads((numeric/'REFERENCE_HOST_RESULT.json').read_text());assert pin(random_raw)==random_receipt['private_reference_vector']
 blob=random_raw.read_bytes();ranges=[]
 for i,pair in enumerate(random_receipt['pairs']):
  words=struct.unpack_from('<65536I',blob,i*65536*4)
  def key(w):return -(w&0x7fffffff)if w>>31 else w
  lo=min(words,key=key);hi=max(words,key=key);amplitude=int(pair['amplitude_bits'],16)
  if pair['adapter']=='185B70':assert exact(lo)>=-exact(amplitude)and exact(hi)<=exact(amplitude)
  else:assert exact(lo)>=0 and exact(hi)<=exact(amplitude)
  ranges.append(dict(adapter=pair['adapter'],amplitude_bits=pair['amplitude_bits'],minimum_bits=f'{lo:08X}',maximum_bits=f'{hi:08X}',minimum_exact=str(exact(lo)),maximum_exact=str(exact(hi)),all_low16_draws=65536))
 eps=Q(1,65536);angle_eps=Q(1,1024);g=exact(0x3C23D70A);reflect=exact(0x3E99999A)
 first_limit=64;second_limit=128;fragment_limit=128
 first_upper=Q(57,8)+first_limit*eps-first_limit*Q(2,1000)-Q(9,1000)*first_limit*(first_limit-1)/2
 old_dy_bound=Q(4,1000)+first_limit*Q(11,1000)
 second_upper=-Q(3,5)+second_limit*(Q(1,4)+eps)-Q(9,1000)*second_limit*(second_limit-1)/2
 maximum_upward=-Q(3,5)+(Q(1,4)+eps+Q(9,2000))**2/(Q(18,1000))
 primary_angles=first_limit*(10+angle_eps)+second_limit*(15+angle_eps)
 fragment_angles=fragment_limit*(20+angle_eps)
 inequalities=[
  bound('One-guard addition absolute error bound: two worst ulps below32',Q(2)*Q(2)**-19,'<',eps),
  bound('Gravity magnitude minus conservative stored error',g-eps,'>',Q(9,1000)),
  bound('Gravity magnitude plus conservative stored error',g+eps,'<',Q(11,1000)),
  bound('Initial descending speed is at most-.002',exact(0xBB449BA6),'<=',-Q(2,1000)),
  bound('Initial descending magnitude below.004',abs(exact(0xBB449BA6)),'<',Q(4,1000)),
  bound('Actual floor below-.6',exact(0xBF19999A),'<=',-Q(3,5)),
  bound('Actual floor above-.601',exact(0xBF19999A),'>',-Q(601,1000)),
  bound('Primary unhit position upper at64 must crossfloor',first_upper,'<',-Q(601,1000)),
  bound('Primary first-impact speed bound',old_dy_bound,'<',Q(3,4)),
  bound('Reflected upward displacement below.25',reflect*Q(3,4)+eps,'<',Q(1,4)),
  bound('Fragment initial upward displacement below.25',2*exact(0x3DCCCCCD)+eps,'<',Q(1,4)),
  bound('Second/fragment unhit position upper at128 must crossfloor',second_upper,'<',-Q(601,1000)),
  bound('Second/fragment positive height envelope below4',maximum_upward,'<',Q(4)),
  bound('Second/fragment displacement magnitude staysbelow2 through128',Q(1,4)+128*Q(11,1000),'<',Q(2)),
  bound('Angular one-guard bound below8192: two worst ulps',2*Q(2)**-11,'<=',angle_eps),
  bound('All primary angles after both flightphases',primary_angles,'<',Q(2561)),
  bound('All fragment angles after its flightphase',fragment_angles,'<',Q(2561)),
  bound('Angular induction stayswithin4096',max(primary_angles,fragment_angles),'<',Q(4096)),
  bound('Ordered degree product cannot exceed45radians',Q(2561)*exact(0x3C8EFA35),'<',Q(45)),
  bound('45radians is safelyinside original small/medium branch',Q(45),'<',exact(0x43490F81))]
 matching=M.parent/'motion-matching03/RESULT.json'
 result=dict(status='FULL_SOURCE_BASIS_NATIVE_PROPOSAL_FROZEN_RETAINED_AOT_POLICY',
  original_source=pin(M/'WORD_JOIN_RECEIPT.json'),extra_original_join=json.loads((R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_text())['extra_function'],
  original_wrapper_matching=pin(matching)if matching.exists()else None,
  matching_limit='Six-cell byte-exact157F40 wrapper is source-order evidence, not callee arithmetic or physicalEE equivalence; parent owns matching matrix history.',
  provenance=pin(M/'MOTION_NATIVE_DERIVATION.json'),
  source_flow=[
   dict(entry='00157F40',program='First X mode0, second Z mode1, third Y mode1, scale mode1, translate mode2. f12/f13/f14 correspond toX/Z/Y.',pc_delays=['157F78/7C','157F90/94','157FA8/AC','157FB8/BC','157FC8/CC']),
   dict(entry='001A06B0',program='radian=ordered scalar MUL(3C8EFA35,degree); sqrt/reciprocal normalize passedaxis; sin122188 then cos121D58; pass(1-cos),sin toRodrigues1A04D0.',pcs=['1A06D8','1A06E8..1A0748','1A074C/750','1A0758/75C','1A0770','1A0778/77C'],axis_reduction='Pinned axes are+unitX/Z/Y. Normsquare exactly1, sqrt1=1, reciprocal1=1, normalization leaves+0/+1 exactly under retainedpolicy. Only this fixed-axis normalization is eliminated.'),
   dict(entries=['00122188','00121D58','0011F220','00121E08'],program='Exact bitbranches<=3F490FD8 directkernel, <=4016CBE3 near±pi/2, <43490F81 medium. Medium positiveCVTtruncate(abs(radian)*3F22F984+.5) toquadrant; splitpi/2 constants and exponent-loss corrections >8/>25; signs/quadrants restored.121E08 bitclearsf12sign inJRdelay121E1C.',native_barrier='abs(radian)>=43490F81 named large-angle reduction unbound; source1203F0 not invented or substituted.'),
   dict(entry='00120C10',program='Source polynomial with stored MUL/ADD order and compensated MULA/MSUB/SUBA/MSUB correction. CVTtiny guard reduces toabs(x)<=31FFFFFF because tinyx truncatesinteger0.',pcs=['120C44..120CA8','120CAC..120CC8','120CD8..120CF8']),
   dict(entry='001202A0',program='Source cosine polynomial; .3-bit threshold3E999999; qxfromabsmantissashift or.28125; compensated MULA/MSUB correction. No hostcos.',pcs=['1202D8..12035C','120364..12038C','120390..1203E0']),
   dict(entry='001A04D0',program='Rodrigues diagonals1-orderedMul(1-axis_i*axis_i,1-cos); sine components orderedMul(axis_i,sin). Cross terms retainexactADD/SUB and signedzero. Native functions specialize named X/Z/Y axes; no genericrotationdefault.',pcs=['1A04F0..1A054C','1A0550..1A0598']),
   dict(entry='001A0440',program='row-vector basis composition next*prior: for eachXYZ semanticcomponent, store prior.right*next.x, add prior.up*next.y, add prior.at*next.z. VU policy has no scalar secondoperand multiplier correction. Separate stores/roundings retained.',pcs=['1A0468..1A0488'],translation='Bothrotationpositions+0; finaladdpriorpos*vf0.w produces+0. Nativefinaltranslation reproduces1A0B30mode2.'),
   dict(entry='001A0900',program='Mode1 scales each entirebasisROW bycorrespondingXYZscale, scaleisSECONDoperand. Positionuntouched; mathpropertybitscleared.',pcs=['1A098C..1A0A18','1A0B04..1A0B18']),
   dict(entries=['00158050','001A0B30'],program='Placementmode0 identityBASIS+verbatimposition; scaledmode2 componentwiseADD(+0,position) normalizes signedzero. This is provedsourceidentity for placement, neverafallback.',pcs=['1A0B5C..1A0BB8','1A0C4C..1A0C7C'],properties='Native2mathbits3forplacementidentitybasis,0scaled. Otheroldcachebits/paddingnotinputandnotclaimed.')],
  all_entropy_lifetime_proof=dict(
   scope='Owned source-created primary/fragment particles under retainedAOT policy, the fixed13source randombindings, and the unmodified sourceper-update particle programs. No arbitrary external state mutation. Independent of wall-clockuptime and spawninterval.',
   exhaustive_random_reference=pin(random_raw),random_reference_receipt=pin(numeric/'REFERENCE_HOST_RESULT.json'),random_ranges=ranges,
   numeric_error_lemma='For stored addition/subtraction of normal-or-zero operandswithabs<16 and resultabs<32, 24bit+oneguard alignment drops<halfoperandULP, finalstore drops<oneoutputULP. Normalization aftercancellation doesnotincrease absoluteerror. TwoULP below32 gives<=2^-18, safely<epsilon2^-16. Underflowzeroerror is muchsmaller. For angleoperandsabs<4096 plusspin<=20, resultabs<8192, analogous twoULP bound<=2^-10. Sourceinteger graph inretainedfpu.hpp pins thislemma; notphysicalEE.',
   first_flight='Primary startsY7.125,dy<-.002. While floor nothit, everygravity subtraction reducesdy by>.009. y_k<=7.125+k*epsilon-.002*k-.009*k*(k-1)/2. At64, upper<-floor, contradiction; firstfloor<=64. AliveY>=-.601 andnonincreasingupper7.125; updateY>=-.601-.75, abs<8, soerrorlemma selfconsistent. Dybound .004+64*.011<.75.',
   bounce='Initialcount2, firstfloor decrements1. Reflection-.3 makesnewdy<.25; nootherupwardphaseexistsforprimary. Secondhit decrements0 andsetsfalling.',
   second_and_fragment_flight='StartYfloor<=-.6. Sourcefragmentdy=.1+nonnegative.1<.25. Generaldy_k<=.25-.009*k, y_k<=-.6+k*(.25+epsilon)-.009*k*(k-1)/2. Continuousquadraticmaximum<4; unhitpositionat128<-floor, sohit<=128. Duringthisintervaldyabs<2 andoldY∈[-.601,4], updateabs<8, provingerrorlemma assumptions. Fragmentcount0 becomes-1 onitsonlyhit, thenfalling.',
   angles='Everyprimaryangle starts0, abs(spin)<=10 firstflight and<=15 secondflight. Fragmentspinabs<=20. Perangleupdate absoluteincrease<=spinbound+2^-10. FirstXpositivewrap subtract360once cannotincreaseabs; second/third conditions inspectspin andneverexecute inactualspin<=20domain. Hence primaryabsangle<2561 andfragmentabsangle<2561. Falling neverupdatesangles. Poolreuse createsnewzeroangles. Arbitrarilylongemitterlife doesnotaccumulateangle acrossparticles.',
   radians='Ordered3C8EFA35*degree multiplier truncation andnonnegativecorrection cannotincreasemagnitude aboveexactproduct. Allsourceangles<2561 giveabsradian<45, strictlybelow43490F81 (~201.06). Large-rangereductionrefusal cannotdropa particleinthisdefinedproducerdomain.',
   exact_rational_checks=inequalities,
   measured_separate='40independentlygenerated continuousactual-amplitude trajectories,5058updates; maxanglebits4426729D, maxradian4139EC82. Empiricalcoverage doesnotreplace all-entropyinequalities.'),
  integer_bounds=[
   'No genericFP/ISA functions inproduction; author-time templates expandfixed nativegame polynomial/compensation/Rodrigues/composition/scale graphs. Nativefloatfields aretyped, bitcastsmediate definedbounded integerarithmetic.',
   '24x24products arepositive<2^48. Scalarsecond-significand correction0or1 cannotunderflowproduct. Allproductshifts23or24 only; exponents areboundedint(-125..381) beforestoredresultclamp/refusal. VUcompositionproducts omitcorrection exactlyaspinnedretainedVUroute.',
   'Additions use24bitmantissas plusoneguard. Alignedmagnitudes<2^25, sum<2^26. Exponentcomparison/swap makesgapnonnegative; gap>25 branchavoids oversizedshift. Cancellation calls countl_zero onlyonnonzero25bitvalue; normalizationleftshift0..24. FusedsourceMSUB keepsproductexponent untilsumstore, includingunderflow; no duplicatedrounding substitute.',
   'Mediumpositivequadrantestimate exponent127..134; CVTtruncate shift150-exp gives16..23, thennrange1..128. float(n) exactforallsupportedroundingmodes. Lookup onlyn<32, indexn-1in0..30 dueC++shortcircuit; array32boundsvalid.',
   'Nativeoutputexponent>=255namednumeric_boundsrefusal; <=0signedzeroflush perretainedpolicy. Sourceproducer scales<=6primary/<=4fragment; polynomial/reducedangle bounded, soactualownedproducerbasisdoesnotapproachoverflow. Arbitraryhugecaller-suppliedscale isnot silentlyadmitted.'
  ],
  measured=dict(reference=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),raw=pin(R/'full-basis-reference.private.bin'),candidate=pin(R/'TRANSFORM_COMPARISON_RESULT.json'),poses=5547,host_rounding_modes=3,comparisons=16641,semantic_words_per_pose=13,mismatches=0,checks=216344),
  portable=pin(R/'PORTABLE_TRANSFORM_PROPOSAL.json'),native_files={k:portable[k]for k in ['header','source','test']},
  failures=[pin(R/'PREPARATION_FAILURE01.json'),pin(R/'PREPARATION_FAILURE02.json'),pin(R/'candidate-failure01/TRANSFORM_COMPARISON_RESULT.json')],
  failure_meaning='Two preparationassertions beforefirstcompiler; firstnativecompile failedtemporarynameshadowing,0comparisons; fixednames only thenfirstcompilednativecandidate passed. Allfailedsource/log/controllerbytespreserved.',
  limitations=['PhysicalEEequivalenceOPEN; selectedretainedAOTarithmeticpolicyexplicit.','NoGS/VUdevice,gueststate,CPU/registerfile,ISAinterpreter orproductionfallback.','Nooriginalexecutable/oracle/gameplay/modelrun.','No cache/padding/wholegameequivalence claim.','Portabletestauthored/unbuiltbyagent; parentowns adoption/build/GPU/falsifiers/gates/publication.'],
  controllers=[pin(R/x)for x in ['prepare_basis_reference.py','author_transform.py','compare_transform.py','prepare_portable_transform_test.py']],canonical_edits=0,commits=0,ledger_credit=0)
 (R/'TRANSFORM_NATIVE_DERIVATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(pin(R/'TRANSFORM_NATIVE_DERIVATION.json')))
if __name__=='__main__':main()
