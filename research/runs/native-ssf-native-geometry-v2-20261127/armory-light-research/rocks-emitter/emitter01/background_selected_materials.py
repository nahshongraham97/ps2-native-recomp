"""Selected103/104 material names via the unchanged authored metadata reader."""
from pathlib import Path
import json
D=Path(__file__).resolve().parent
path=D/"background_frame_alias.py"
# Execute only the inspector prefix, before its output formation; it reuses the
# pinned fixed metadata parser and reads original payload without writing it.
prior=D.parent/"render-owner01/inspect_rock_metadata.py"
text=prior.read_text()
driver=(D/"background_frame_alias.py").read_text()
driver=driver[:driver.index("selected=[")]
exec(compile(driver,str(path)+"::input","exec"))
middle=text[text.index("geometries=[]"):text.index("textures=[")]
middle=middle.replace("for i,g in enumerate(gc[1:]):","for i,g in enumerate(gc[1:]):\n if i not in (103,104):continue")
exec(compile(middle,str(prior)+"::selected_materials","exec"))
names={m["texture_name"] for g in geometries for m in g["materials"] if m["textured"]}
texture_rows=[e for e in section["entries"] if (e["type"]&0x3fffffff)==3]
# Names in SEC are not texture-body identity. Select by recorded read-order
# ordinal only after inspecting each original texture body string separately.
out=dict(schema="mkar.background.selected-material-metadata.v1",geometry=geometries,referenced_texture_body_names=sorted(names),
 texture_record_directory=texture_rows,reader=pin(prior),controller=pin(Path(__file__)),
 limits=["Directory names are not substituted for body names.","No VIF or GPU execution."])
(D/"BACKGROUND_103_104_MATERIAL_METADATA.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(dict(geometry=geometries,names=sorted(names)),indent=2))

