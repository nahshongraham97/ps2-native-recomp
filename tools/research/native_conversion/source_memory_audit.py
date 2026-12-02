"""Semantic negative gate for generated native memory and field borrows.

No count, identifier spelling, array rename, or std::uint32_t declaration can
turn an ELF address window/device address into native immutable data. Positive
ownership/ABI/whole-function/production execution gates remain separate.
"""
from __future__ import annotations
import ast,json,re
from pathlib import Path
try:
    from . import evidence as e
    from . import audit_native_readonly as ro
except ImportError:
    import evidence as e
    import audit_native_readonly as ro

# Observed in the freshly built native field-view archive. No prefix/wildcard.
NATIVE_FIELD_REF_ERROR_UNDEFS=frozenset({
    "_Unwind_Resume", "std::logic_error::logic_error(char const*)", "std::logic_error::~logic_error()",
    "vtable for __cxxabiv1::__class_type_info", "vtable for __cxxabiv1::__si_class_type_info",
    "__cxa_allocate_exception", "__cxa_free_exception", "__cxa_throw", "__gxx_personality_seh0", "memcpy",
})

def device_values_from_source(path):
    text=Path(path).read_text(encoding="utf-8-sig")
    match=re.search(r"constexpr\s+std::uint32_t\s+kBase\s*\[\s*10\s*\]\s*=\s*\{([^}]+)\}",text)
    e.require(match is not None,"actual_DMAC_address_table_source_missing")
    values=[int(value,16)for value in re.findall(r"0x([0-9a-fA-F]+)[uUlL]*",match[1])]
    e.require(len(values)==len(set(values))==10,"actual_DMAC_address_table_identity")
    return {"source":e.pin(path),"values":values,"scope":"Actual current DMAC kBase device role; numeric equality alone grants no ownership/native service contract"}

def simple_constant(expression,state):
    """Evaluate only generated scalar expressions, with unknowns preserved."""
    value=expression.strip()
    value=re.sub(r"static_cast\s*<[^<>]+>\s*\(","(",value)
    value=re.sub(r"\bsext32\s*\(","(",value)
    value=re.sub(r"(0x[0-9a-fA-F]+|\b\d+)[uUlL]+\b",r"\1",value)
    try:tree=ast.parse(value,mode="eval")
    except SyntaxError:return None
    def walk(node):
        if isinstance(node,ast.Constant)and isinstance(node.value,int):return node.value
        if isinstance(node,ast.Name):return state.get(node.id)
        if isinstance(node,ast.UnaryOp):
            operand=walk(node.operand)
            if operand is None:return None
            if isinstance(node.op,ast.USub):return -operand
            if isinstance(node.op,ast.Invert):return ~operand
            if isinstance(node.op,ast.UAdd):return operand
        if isinstance(node,ast.BinOp):
            left,right=walk(node.left),walk(node.right)
            if left is None or right is None:return None
            operations={ast.Add:lambda:left+right,ast.Sub:lambda:left-right,ast.BitOr:lambda:left|right,ast.BitAnd:lambda:left&right,ast.BitXor:lambda:left^right,ast.LShift:lambda:left<<right,ast.RShift:lambda:left>>right,ast.Mult:lambda:left*right}
            operation=operations.get(type(node.op));return operation()if operation else None
        return None
    try:return walk(tree.body)
    except (ValueError,OverflowError,MemoryError):return None

def inspect_field_ref(header):
    if "class NativeFieldRef"not in header:return {"present":False,"error_support_allowed":False,"issues":[]}
    start=header.index("class NativeFieldRef");brace=header.index("{",start);end=e.balanced(e.mask_cpp(header),brace);body=header[start:end]
    masked=e.mask_cpp(body);issues=[]
    for token in ("reinterpret_cast","std::memcpy","uintptr_t","[","address", "offset"):
        if token in masked:issues.append({"code":"native_field_ref_opaque_address_or_index_model","token":token})
    if body.count('throw std::logic_error("unbound_native_field_view")')!=2:
        issues.append({"code":"native_field_ref_missing_exact_named_get_set_refusal"})
    if not all(token in body for token in ("Direct* value_{}", "Other* alternate_{}", "if (value_) return *value_", "if (alternate_) return std::bit_cast<T>(*alternate_)", "if (value_) { *value_ = value; return; }", "if (alternate_) { *alternate_ = std::bit_cast<Alternate>(value); return; }")):
        issues.append({"code":"native_field_ref_borrow_or_float_alias_structure_changed"})
    return {"present":True,"error_support_allowed":not issues,"issues":issues,"lifetime_scope":"Nonowning typed scalar borrow; caller ownership/lifetime and nonescape require independent function/production proof"}

def source_alias_policy_from_source(memory_path):
    text=Path(memory_path).read_text()
    match=re.search(r"if\s*\(a\s*>=\s*(0x[0-9a-fA-F]+)u?\s*&&\s*a\s*<\s*(0x[0-9a-fA-F]+)u?\)\s*return\s+a\s*&\s*(0x[0-9a-fA-F]+)u?",text)
    e.require(match is not None,"source_KSEG_alias_policy_unbound")
    low,high,mask=[int(v,16)for v in match.groups()]
    e.require((low,high,mask)==(0x80000000,0xc0000000,0x1fffffff),"source_KSEG_alias_policy_changed")
    return {"source":e.pin(memory_path),"alias_bases":[low,low+mask+1],"physical_limit":mask+1,
            "scope":"Negative aliases of authenticated source intervals only; never a production mapper or arbitrary MMIO numeric classification"}

def source_address_roles(segments, *, image_identity, alias_policy=None):
    """Negative source-role intervals; no pointer type or owner is inferred."""
    roles=[]
    for index,segment in enumerate(segments):
        begin=segment["vaddr"];size=segment["memory_size"];file_size=segment["file_size"]
        e.require(isinstance(begin,int)and isinstance(size,int)and isinstance(file_size,int)and
                  0<=begin<=0xffffffff and 0<=file_size<=size and begin+size<=2**32,
                  "source_role_segment_bounds")
        roles.append({"image_identity":image_identity,"segment_index":index,"begin":begin,"end_exclusive":begin+size,
                      "file_size":file_size,"role":"unproved_original_image_code_data_or_zero_storage_role"})
    if alias_policy:
        for row in list(roles):
            if row["end_exclusive"]<=alias_policy["physical_limit"]:
                for base in alias_policy["alias_bases"]:
                    roles.append(dict(row,begin=row["begin"]+base,end_exclusive=row["end_exclusive"]+base,
                                      role="unproved_source_cached_uncached_alias",alias_policy_source=alias_policy["source"]))
    return roles

def audit_source_address_observables(functions, roles):
    """Conservative generated scalar taint; the compiler supplies the CFG gate.

    A range hit is an unresolved semantic prerequisite, never positive pointer
    inference. Null/boolean and constants outside all authenticated intervals
    carry no original-address role. Unproved FPR bit patterns are not exceptions.
    """
    issues=[];constructions=[]
    def hits(value):
        if value is None:return []
        value &= 0xffffffff
        return [r for r in roles if r["begin"]<=value<r["end_exclusive"]]
    for function in functions:
        state={};taint={};has_control=bool(re.search(r"\b(?:if|goto|switch|while|for)\b",function["body"]))
        for match in re.finditer(r"([^;{}]+)([;{}])",function["body"]):
            statement=re.sub(r"(?:^|\n)\s*[A-Za-z_]\w*:(?!:)\s*","",match[1]).strip();assignment=re.fullmatch(r"(?:\[\[maybe_unused\]\]\s*)?(?:std::uint(?:32|64)_t\s+)?(r\d+)\s*=(?!=)\s*(.+)",statement,re.S)
            expression=assignment[2]if assignment else statement
            refs=set(re.findall(r"\br\d+\b",expression));inherited=[v for name in refs for v in taint.get(name,[])]
            value=simple_constant(expression,state);literal_roles=[]
            for token in re.findall(r"0[xX][0-9a-fA-F]+[uUlL]*|\b\d+[uUlL]*\b",expression):
                literal_roles.extend(hits(int(re.sub(r"[uUlL]+$","",token),0 if token.lower().startswith("0x")else 10)))
            affected=hits(value)+inherited+literal_roles
            affected=list({(r["image_identity"],r["segment_index"],r["begin"],r["end_exclusive"]):r for r in affected}.values())
            if assignment:
                name=assignment[1];state[name]=value
                if affected:taint[name]=affected;constructions.append({"function":function["name"],"register":name,"expression":expression,"possible_value":value,"source_roles":affected})
                else:taint.pop(name,None)
                if affected and has_control:
                    issues.append({"function":function["name"],"code":"source_image_address_role_construction_under_control_requires_CFG_binding_proof","statement":statement,"source_roles":affected})
            elif affected:
                issues.append({"function":function["name"],"code":"source_image_address_role_observable_requires_native_data_callback_or_scalar_binding","statement":statement,"source_roles":affected,"possible_value":value})
    affected={r["function"]for r in issues};by_name={f["name"]:f for f in functions}
    changed=True
    while changed:
        changed=False
        for function in functions:
            bad=sorted({call["name"]for call in ro.calls(function)}&affected)
            if bad and function["name"]not in affected:
                affected.add(function["name"]);changed=True
                issues.append({"function":function["name"],"code":"callee_has_unproved_source_image_address_role","callees":bad})
    return {"roles":roles,"constructions":constructions,"issues":issues,"affected_functions":sorted(affected),
            "scope":"Negative ambiguous address-role prerequisite only; no positive scalar/pointer/ownership inference"}

def audit_source_address_service_families(functions):
    """Negative ABI prerequisites for dataflow-shaped platform encodings.

    No entry address/name whitelist is used. The original caller/consumer
    contract remains separate; matching scalar bit arithmetic cannot discharge
    a native service boundary merely by passing numerical differential tests.
    """
    def symbolic(expression,state):
        value=expression.strip();value=re.sub(r"static_cast\s*<[^<>]+>\s*\(","(",value);value=re.sub(r"\bsext32\s*\(","(",value)
        value=re.sub(r"(0x[0-9a-fA-F]+|\b\d+)[uUlL]+\b",r"\1",value)
        try:tree=ast.parse(value,mode="eval")
        except SyntaxError:return None
        def walk(node):
            if isinstance(node,ast.Constant)and isinstance(node.value,int):return ("const",node.value&0xffffffff)
            if isinstance(node,ast.Name):return state.get(node.id,("input",node.id))
            if isinstance(node,ast.UnaryOp)and isinstance(node.op,ast.USub):
                item=walk(node.operand);return ("const",(-item[1])&0xffffffff)if item and item[0]=="const"else None
            if isinstance(node,ast.BinOp):
                left,right=walk(node.left),walk(node.right)
                if left is None or right is None:return None
                operation={ast.BitAnd:"and",ast.BitOr:"or",ast.Add:"add",ast.RShift:"rshift",ast.LShift:"lshift"}.get(type(node.op))
                if not operation:return None
                if left[0]==right[0]=="const":
                    a,b=left[1],right[1];ops={"and":lambda:a&b,"or":lambda:a|b,"add":lambda:a+b,"rshift":lambda:a>>b,"lshift":lambda:a<<b}
                    return ("const",ops[operation]()&0xffffffff)
                if operation in("add","or")and right==("const",0):return left
                if operation in("add","or")and left==("const",0):return right
                return (operation,left,right)
            return None
        try:return walk(tree.body)
        except(ValueError,OverflowError,MemoryError):return None
    issues=[]
    for function in functions:
        state={};nibble_inputs=set()
        for match in re.finditer(r"([^;{}]+)([;{}])",function["body"]):
            statement=re.sub(r"(?:^|\n)\s*[A-Za-z_]\w*:(?!:)\s*","",match[1]).strip()
            for branch in re.finditer(r"\b(r\d+)\s*(?:==|!=)\s*(r\d+)\b",statement):
                pair=[state.get(branch[1]),state.get(branch[2])]
                for shifted,seven in (pair,pair[::-1]):
                    if shifted and shifted[0]=="rshift"and shifted[2]==("const",28)and seven==("const",7):nibble_inputs.add(shifted[1])
            assignment=re.fullmatch(r"(?:\[\[maybe_unused\]\]\s*)?(?:std::uint(?:32|64)_t\s+)?(r\d+)\s*=(?!=)\s*(.+)",statement,re.S)
            if assignment:
                state[assignment[1]]=symbolic(assignment[2],state)
                expression=state[assignment[1]]
                if expression and expression[0]=="or":
                    for payload,flag in ((expression[1],expression[2]),(expression[2],expression[1])):
                        if flag!=("const",0x80000000)or not payload or payload[0]!="and":continue
                        for source,mask in ((payload[1],payload[2]),(payload[2],payload[1])):
                            if mask==("const",0x0fffffff)and source in nibble_inputs:
                                issues.append({"function":function["name"],"code":"source_DMA_scratchpad_address_encoding_requires_native_transfer_boundary_ABI",
                                  "statement":statement,"source_input_expression":source,"payload_mask":0x0fffffff,"encoded_scratchpad_flag":0x80000000,
                                  "scope":"Source-shaped ABI refusal; caller/consumer and native service proof required, no pointer/owner inference"})
    return issues

def audit_generated_source(cpp,header,*,image,segments,regions,device_role=None,source_roles=None):
    result=ro.audit_text(cpp,image,segments,regions)
    issues=list(result["issues"]);functions=ro.functions(cpp);values=set((device_role or {}).get("values",[]))
    device_results=[];presence_results=[]
    known_uses={(row["function"],row["helper"])for row in result["uses"]}
    for function in functions:
        for call in ro.calls(function):
            if call["name"]in result["byte_readers"]and (function["name"],call["name"])not in known_uses:
                issues.append({"function":function["name"],"code":"byte_reader_call_requires_bound_native_data_contract_or_supported_syntax","helper":call["name"]})
    # Fail closed for a materialized image window even when an unsupported
    # typedef/helper alias would otherwise prevent recognizing the reader.
    for array in result["arrays"]:
        if array.get("image_window_matches"):
            bound=[function["name"]for function in functions if re.search(r"\b"+re.escape(array["name"])+r"\b",function["body"])]
            for name in bound or [None]:
                issues.append({"function":name,"code":"materialized_ELF_address_window_requires_native_data_contract","array":array["name"],"image_window_matches":array["image_window_matches"]})
    # Recognize typed-array laundering by structure and values, not its name.
    for array in ro.arrays(cpp):
        body=e.mask_cpp(cpp)[array["start"]:array["end"]]
        initializer=body[body.index("{")+1:-1]
        tokens=re.findall(r"0[xX][0-9a-fA-F]+|\b\d+",initializer)
        scalar_values=[int(x,16)if x.lower().startswith("0x")else int(x)for x in tokens]
        if array["cpp_type"] in {"std::uint32_t","uint32_t","std::uintptr_t","uintptr_t","unsigned int"}and scalar_values and set(scalar_values)<=values:
            for function in functions:
                if re.search(r"\b"+re.escape(array["name"])+r"\s*\[",function["body"]):
                    row={"function":function["name"],"array":array["name"],"possible_results":scalar_values,"code":"typed_device_address_table_requires_native_service_contract"};device_results.append(row);issues.append(row)
    for function in functions:
        state={};return_literals=[];presence={};parameters=set(re.findall(r"\barg_s(\d+)\b",function["params"]))
        for statement in re.finditer(r"\br(\d+)\s*=(?!=)\s*([^;]+);|\breturn\s+([^;]+);|\bif\s*\(([^{};]+)\)",function["body"]):
            if statement[1]is not None:
                register="r"+statement[1];expression=statement[2];state[register]=simple_constant(expression,state)
                if statement[1]in parameters and (re.fullmatch(r"\s*1ull\s*",expression)or re.search(r"arg_s\d+\.present\s*\?\s*1ull\s*:\s*0ull",expression)):
                    presence[register]=register
                elif re.fullmatch(r"\s*r\d+\s*",expression)and expression.strip()in presence:presence[register]=presence[expression.strip()]
                else:presence.pop(register,None)
            elif statement[3] is not None:
                value=simple_constant(statement[3],state)
                if value in values:return_literals.append(value)
                refs=set(re.findall(r"\br\d+\b",statement[3]))&presence.keys()
                if refs:presence_results.append({"function":function["name"],"code":"presence_value_returned_as_pointer_identity","registers":sorted(refs)})
            else:
                text=statement[4];refs=set(re.findall(r"\br\d+\b",text))&presence.keys()
                if refs and (len(refs)>1 or re.search(r"(?<![=!])(?:<=|>=|<|>)",text)):
                    presence_results.append({"function":function["name"],"code":"presence_value_used_as_pointer_identity_or_order","condition":text})
        if return_literals:
            row={"function":function["name"],"code":"scalar_device_address_result_requires_native_service_contract","possible_results":return_literals};device_results.append(row);issues.append(row)
    issues.extend(presence_results)
    roles=source_roles if source_roles is not None else source_address_roles(segments,image_identity="authenticated_primary_image")
    source_addresses=audit_source_address_observables(functions,roles);issues.extend(source_addresses["issues"])
    service_roles=audit_source_address_service_families(functions);issues.extend(service_roles)
    field_ref=inspect_field_ref(header);issues.extend(field_ref["issues"])
    affected=sorted(set(result["affected_functions"])|{issue["function"]for issue in issues if issue.get("function")})
    return {"schema":"mkar.generated-native-semantic-audit/v1","passed":not issues,"issues":issues,"affected_functions":affected,"readonly":result,"source_addresses":source_addresses,"source_address_service_prerequisites":service_roles,"device_results":device_results,"device_role":device_role,"presence_observables":presence_results,"field_ref":field_ref,"native_admission":False,"scope":"Negative semantic structure/source role gate only; ownership, recovered ABI, whole-function comparison and actual production execution remain independent"}

def audit_generated_files(cpp_path,hpp_path,image_path,generator_path,dmac_path):
    raw=Path(image_path).read_bytes();memory_path=Path(dmac_path).parent/"memory.cpp";policy=source_alias_policy_from_source(memory_path)
    roles=source_address_roles(e.elf_segments(raw),image_identity=e.sha_bytes(raw),alias_policy=policy)
    result=audit_generated_source(Path(cpp_path).read_text(),Path(hpp_path).read_text(),image=raw,segments=e.elf_segments(raw),regions=ro.parse_regions(generator_path),device_role=device_values_from_source(dmac_path),source_roles=roles)
    result["inputs"]=[e.pin(p)for p in (cpp_path,hpp_path,image_path,generator_path,dmac_path,memory_path,Path(__file__),Path(ro.__file__),Path(e.__file__))]
    return result

def require_generated_files(cpp_path,hpp_path,image_path,generator_path,dmac_path):
    result=audit_generated_files(cpp_path,hpp_path,image_path,generator_path,dmac_path)
    if not result["passed"]:raise AssertionError("Native semantic memory/ABI gate refused: "+json.dumps(result["issues"],sort_keys=True))
    return result
