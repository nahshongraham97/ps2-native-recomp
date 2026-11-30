from pathlib import Path
import struct,json,hashlib,copy
O=Path(r'D:\Codex\work\mkar-material-pass-proof\asset-pipeline')
f=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
bits=lambda x:struct.unpack('<f',struct.pack('<I',x))[0]
K=bits(0x3b011b50);IK=bits(0x3b808081);S=bits(0x437f0001);CL=bits(0x4300199a)
def color(x,plant=None):
 P=[f(v*(IK if plant=='wrong_textured_scale' else K))for v in x['material_rgba'][:3]];Pa=f(x['material_rgba'][3]*(IK if plant=='wrong_alpha_scale' else K));M=[f(v*255)for v in P];V=[f(v*(1 if plant=='omitted_material_double' else (255 if plant=='prelit_uses_lighting_coefficient' else 2)))for v in P];Va=f(Pa*(255 if plant=='alpha_uses_lighting_coefficient' else 2))
 ka=f(f(x['surface_ambient']*S)*IK);kd=f(f(x['surface_diffuse']*S)*IK)
 d=[f(f(f(x['inverse_basis'][0][j]*x['direction_world'][0])+f(x['inverse_basis'][1][j]*x['direction_world'][1]))+f(x['inverse_basis'][2][j]*x['direction_world'][2]))for j in range(3)]
 scale=1/127 if plant=='normal_divisor_127' else 1/128
 if plant=='extra_frame_scale':scale*=x.get('frame_scale_reciprocal',1)
 D=[f(f(v*scale)*(-1 if plant!='reversed_direction'else 1))for v in d]
 dot=max(f(f(f(D[0]*x['normal_s8'][0])+f(D[1]*x['normal_s8'][1]))+f(D[2]*x['normal_s8'][2])),0)
 amb=[0 if plant=='dropped_ambient' else f(f(M[j]*x['ambient_rgb'][j])*ka)for j in range(3)];direct=[f(f(M[j]*x['direction_rgb'][j])*kd)for j in range(3)]
 prelit=x['vertex_rgba'];q=[f(f(f(prelit[j]*V[j])+amb[j])+f(direct[j]*dot))for j in range(3)]+[f(prelit[3]*Va)]
 out=[int(min(v,255 if plant=='wrong_clamp_255'else CL))for v in q]
 return out,dict(P=P,Pa=Pa,M_lighting=M,V_vertex=V,Va_vertex=Va,k_ambient=ka,k_diffuse=kd,direction_object=d,negative_direction_div128=D,dot=dot,ambient_weighted=amb,directional_weighted=direct,preclamp=q)
base=dict(native_attributes_already_serialized=True,normal_s8=[0,0,127],vertex_rgba=[0,0,0,255],material_rgba=[255,255,255,255],surface_ambient=1.,surface_diffuse=1.,ambient_rgb=[0.,0.,0.],direction_rgb=[1.,1.,1.],direction_world=[0.,0.,-1.],inverse_basis=[[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]],frame_scale_reciprocal=1.)
cases=[]
def case(name,changes,expect,pcs):
 x=copy.deepcopy(base);x.update(changes);out,terms=color(x);assert out==expect,(name,out,expect);cases.append(dict(name=name,input=x,expected_gs_vertex_rgba=expect,terms=terms,source_pcs=pcs))
case('opposite_direction_front',{},[127,127,127,128],['00b8-00d0','00f8','0158','0188-0198','1008-1058'])
case('opposite_direction_back',dict(direction_world=[0.,0.,1.]),[0,0,0,128],['0158','1038','1058'])
case('black_prelit_zero_lighting',dict(direction_rgb=[0.,0.,0.]),[0,0,0,128],['01a0','1040-1058','10a8','10e8'])
case('nonzero_prelit_colored_material_partial_alpha',dict(vertex_rgba=[64,64,64,128],material_rgba=[255,128,64,64],ambient_rgb=[0.,0.,0.],direction_rgb=[0.,0.,0.]),[64,32,16,32],['0180','0190','01a0','1040','1048','10a8','10e8'])
case('nonuniform_frame_direction_z',dict(inverse_basis=[[.5,0.,0.],[0.,f(1/3),0.],[0.,0.,f(.2)]],frame_scale_reciprocal=5.),[25,25,25,128],['00b8-00d0','00f8','0158','1008-1058'])
case('normal_divisor_sensitive_frame_x',dict(normal_s8=[127,0,0],direction_world=[-1.,0.,0.],inverse_basis=[[.5,0.,0.],[0.,f(1/3),0.],[0.,0.,f(.2)]],frame_scale_reciprocal=5.),[63,63,63,128],['00f8','1008-1018','1038','1058'])
case('signed_normal_negative128',dict(normal_s8=[-128,0,0],direction_world=[1.,0.,0.]),[128,128,128,128],['1000','1008-1018','1038','10a8','10e8'])
case('ambient_only',dict(direction_rgb=[0.,0.,0.],ambient_rgb=[.5,.25,0.]),[64,32,0,128],['00a0','00c8','0140','0160','1048'])
case('source_clamp_128_1',dict(vertex_rgba=[255,255,255,255],direction_rgb=[0.,0.,0.]),[128,128,128,128],['0190','01a0','2870','2888','28b0','10a8','10e8'])
plants=[]
for c,p in [('nonzero_prelit_colored_material_partial_alpha','wrong_textured_scale'),('nonzero_prelit_colored_material_partial_alpha','omitted_material_double'),('nonzero_prelit_colored_material_partial_alpha','prelit_uses_lighting_coefficient'),('nonzero_prelit_colored_material_partial_alpha','wrong_alpha_scale'),('nonzero_prelit_colored_material_partial_alpha','alpha_uses_lighting_coefficient'),('normal_divisor_sensitive_frame_x','normal_divisor_127'),('nonuniform_frame_direction_z','extra_frame_scale'),('ambient_only','dropped_ambient'),('opposite_direction_front','reversed_direction'),('source_clamp_128_1','wrong_clamp_255')]:
 row=next(r for r in cases if r['name']==c);out,_=color(row['input'],p);assert out!=row['expected_gs_vertex_rgba'];plants.append(dict(name=p,case=c,expected=row['expected_gs_vertex_rgba'],planted=out,rejected=True))
res=dict(status='SOURCE_DERIVED_MATHEMATICAL_VECTORS_NOT_ORACLE_EQUIVALENCE',arithmetic_scope='Ordered binary32 reference values for robust integer-result cases; no claim of every EE/VU product-bit or near-boundary equivalence. No guest execution.',selected_program='005818d0',original_elf_sha256='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f',native_credit_added=0,constant_words=dict(material_scale_textured='3b011b50',surface_scale='437f0001',surface_inverse_scale='3b808081',direction_normal_scale='3c000000',vertex_material_scale='40000000',lighting_material_scale='437f0000',upper_clamp='4300199a'),cases=cases,plants=plants)
(O/'BASE_ARMORY_VECTORS.json').write_text(json.dumps(res,indent=2)+'\n',newline='\n');print('PASS_MATHEMATICAL_VECTORS',len(cases),'PLANTS',len(plants));print([(r['name'],r['expected_gs_vertex_rgba'])for r in cases]);print([(r['name'],r['planted'])for r in plants])
