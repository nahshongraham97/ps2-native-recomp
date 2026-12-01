"""Reuse pinned metadata-only RW reader; authentic BACKGROUND frame aliases."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
prior=D.parent/"render-owner01/inspect_rock_metadata.py"
text=prior.read_text()
prefix=text[:text.index("geometries=[]")]
prefix=prefix.replace("D=Path(__file__).parent;","")
prefix=prefix.replace("if x['name']=='ARMORY_ROCKS'","if x['name']=='BACKGROUND'")
prefix=prefix.replace("'6beb67e68ca219db2be4953e6a2d07d8f019163cc96a7db657b3f1d2a788bc0e'","'3c0441d1c9d0dcb200f0825891b3e372a9b5d191f2003375052894c95bc6de00'")
prefix=prefix.replace("assert(first,last,chunk_id,body_bytes)==(42,42,16,18444)","assert(first,last,chunk_id)==(0,41,16)")
exec(compile(prefix,str(prior)+"::reused_metadata_prefix","exec"))
selected=[a for a in atoms if a.get("source_selector_low12")==0x10]
assert len(selected)==1
a=selected[0];index=a["frame"];assert index<len(frames)
def ancestors(i):
 seen=set();out=[]
 while i!=-1:
  assert 0<=i<len(frames) and i not in seen
  seen.add(i);out.append(i);i=frames[i]["parent"]
 return out
chains={f["index"]:ancestors(f["index"]) for f in frames}
affected=[a for a in atoms if index in chains[a["frame"]]]
same=[a for a in atoms if a["frame"]==index]
children=[f for f in frames if f["parent"]==index]
descendants=[f for f in frames if index in chains[f["index"]] and f["index"]!=index]
g=gc[a["geometry"]+1];assert g["id"]==15
p=g["begin"]+12;flags,tri,vert,morph=struct.unpack_from("<4I",b,p)
frame_range=fr[0]
out=dict(schema="mkar.background.selector10.frame-alias.v1",status="AUTHENTIC_FIXED_FRAME_ATOMIC_METADATA_NOT_NATIVE_BINDING_OR_FRAME_UPDATE_PARITY",
 resource=dict(**entry,pak_absolute_offset=offset),directory=pin(directory),metadata_reader=pin(prior),controller=pin(Path(__file__)),
 rw_offset_in_record=skip,rw_extent=dict(bytes=n,sha256=sha(b)),clump_atomic_count=count,geometry_count=geometry_count,frame_count=frame_count,
 selected_atomic=a,selected_frame=frames[index],ancestry=[frames[i] for i in reversed(chains[index])],same_frame_atomics=same,
 direct_children=children,descendant_frames=descendants,all_atomics_affected_by_frame_translation=affected,
 selected_geometry=dict(geometry_index=a["geometry"],extent=extent(g),flags=f"{flags:08x}",declared_triangles=tri,declared_vertices=vert,morph_count=morph),
 serialized_frame_table=extent(frame_range),serialized_selected_frame_range=dict(offset_in_rw=frames[index]["offset_in_rw"],bytes=56,sha256=sha(span(frames[index]["offset_in_rw"],56))),
 limits=["Only existing authored metadata-reader prefix reused, no VIF decoder/parser replacement.","Current native loader's per-selected-atomic ancestry cloning must be compared against this alias topology before actual frame correspondence is admitted.",
 "Source constructor/profile and task ordering are separate proof obligations; bytes alone do not prove later flags or cadence."])
(D/"BACKGROUND_SELECTOR10_FRAME_ALIAS.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(dict(selected=a,same_frame_atomics=len(same),children=len(children),descendants=len(descendants),affected_atomic_ordinals=[x["serialized_atomic_ordinal"] for x in affected],geometry=out["selected_geometry"]),indent=2))

