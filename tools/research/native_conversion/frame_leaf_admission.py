"""Generate a typed diagnostic owner-graph adapter and compare actual Frames.

Uses private source copies with friend/trace seams, actual production Session,
Core0403, frame allocation, guards and mark_dirty. A generated statement-order
repair and returned-input ABI adapter remain disposable proposals. Unimported
object/plugin and full Cpu contracts remain OPEN; no ledger credit is written.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import struct
import sys

sys.dont_write_bytecode = True
if __package__:
    from . import admission_gate as gate
    from . import mechanical_evidence as mech
else:
    import admission_gate as gate
    import mechanical_evidence as mech


ADAPTER_HEADER = r'''#pragma once
#include "mka/retail_renderer_frames.hpp"
#include <cstdint>
#include <optional>
#include <span>
#include <vector>
namespace mka::retail {
struct AdmissionFrameFields {unsigned flags,root,previous,next,queued;};
struct AdmissionFrameEffect {unsigned owner,field,value;};
struct AdmissionFrameState {std::vector<AdmissionFrameFields> fields;unsigned first,last;};
class NativeFrameAdmissionAdapter {
public:
 static bool seed(NativeRetailRendererFrames&,std::span<const NativeRetailRendererFrameHandle>,std::span<const AdmissionFrameFields>,unsigned,unsigned,RetailRendererFrameFailure&);
 static AdmissionFrameState snapshot(NativeRetailRendererFrames&);
 static std::vector<AdmissionFrameEffect> effects();
 static void disable()noexcept;
};
}
'''

TRACE = r'''
namespace admission_frame_trace {
thread_local std::vector<NativeRetailRendererFrameRecord*> nodes;
thread_local AdmissionFrameEffect records[128];
thread_local unsigned count{};
thread_local bool enabled{};
unsigned id(NativeRetailRendererFrameRecord* node)noexcept{
 if(!node)return 0;
 for(unsigned n=0;n<nodes.size();++n)if(nodes[n]==node)return n+1;
 return 0xffffffffu;
}
void scalar(NativeRetailRendererFrameRecord* owner,unsigned field,unsigned value)noexcept{
 if(enabled){if(count>=128)std::terminate();records[count++]={id(owner),field,value};}
}
void link(NativeRetailRendererFrameRecord* owner,unsigned field,NativeRetailRendererFrameRecord* value)noexcept{scalar(owner,field,id(value));}
}
'''

ADAPTER_SOURCE = r'''
namespace mka::retail {
bool NativeFrameAdmissionAdapter::seed(NativeRetailRendererFrames& owner,std::span<const NativeRetailRendererFrameHandle> handles,std::span<const AdmissionFrameFields> input,unsigned first,unsigned last,RetailRendererFrameFailure& failure){
 using namespace admission_frame_trace;enabled=false;nodes.clear();count=0;
 if(handles.size()!=input.size()||first>input.size()||last>input.size())return false;
 for(const auto& handle:handles){auto record=owner.record(handle,failure);if(!record)return false;nodes.push_back(record.get());}
 const auto node=[&](unsigned n){if(n>nodes.size())throw std::runtime_error("unbound native graph ID");return n?nodes[n-1]:nullptr;};
 for(unsigned i=0;i<input.size();++i){auto* record=nodes[i];const auto& value=input[i];
  if(value.flags>255)return false;record->flags=static_cast<std::uint8_t>(value.flags);
  record->root=node(value.root);record->dirty_previous=node(value.previous);record->dirty_next=node(value.next);record->queued=value.queued!=0;
 }
 owner.dirty_first_=node(first);owner.dirty_last_=node(last);enabled=true;return true;
}
AdmissionFrameState NativeFrameAdmissionAdapter::snapshot(NativeRetailRendererFrames& owner){
 using namespace admission_frame_trace;AdmissionFrameState result;
 for(const auto* record:nodes)result.fields.push_back({record->flags,id(record->root),id(record->dirty_previous),id(record->dirty_next),record->queued});
 result.first=id(owner.dirty_first_);result.last=id(owner.dirty_last_);return result;
}
std::vector<AdmissionFrameEffect> NativeFrameAdmissionAdapter::effects(){using namespace admission_frame_trace;return {records,records+count};}
void NativeFrameAdmissionAdapter::disable()noexcept{admission_frame_trace::enabled=false;admission_frame_trace::nodes.clear();}
}
'''

MAIN = r'''
#include "frame_adapter.hpp"
#include <fstream>

void connected_cases(const std::filesystem::path& root){
 unsigned groups{};
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;auto h=owner->create_base_frame(f);check(bool(h),"NORMAL_FRAME_BIRTH");
  auto result=owner->mark_dirty_with_identity(*h,f);check(result&&result->same_identity(*h),"NORMAL_TYPED_IDENTITY");
  auto state=owner->observe(*h,f);check(state&&state->private_flags==15,"NORMAL_FLAGS");
  check(owner->mark_dirty(*h,f),"ACTUAL_BOOL_WRAPPER_CALLS_TYPED_PRODUCTION_API");++groups;
  NativeFrameAdmissionAdapter::disable();renderer_required::destroy_core_plugin_0403(*x.core());
 }
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;auto p=owner->create_base_frame(f),c=owner->create_base_frame(f);check(p&&c&&owner->add_child(*p,*c,f),"ACTUAL_PARENT_ROOT_BIRTH");
  auto result=owner->mark_dirty_with_identity(*c,f);check(result&&result->same_identity(*c)&&!result->same_identity(*p),"PARENT_SELECTED_IDENTITY");
  auto child=owner->observe(*c,f),parent=owner->observe(*p,f);check(child&&parent&&(child->private_flags&12)==12&&(parent->private_flags&3)==3,"PARENT_ROOT_FLAGS");++groups;
  renderer_required::destroy_core_plugin_0403(*x.core());
 }
 {
  Fixture x(root),y(root);auto a=x.module(),b=y.module();RetailRendererFrameFailure f;auto h=b->create_base_frame(f);check(bool(h),"FOREIGN_FRAME_BIRTH");
  auto result=a->mark_dirty_with_identity(*h,f);check(!result&&f.kind==RetailRendererFrameError::foreign_owner,"FOREIGN_OWNER_NAMED_REFUSAL");
  auto state=b->observe(*h,f);check(state&&state->private_flags==0,"FOREIGN_OWNER_UNTOUCHED");check(a->dirty_roots(f)->empty()&&b->dirty_roots(f)->empty(),"FOREIGN_OWNER_QUEUES_UNTOUCHED");++groups;
  renderer_required::destroy_core_plugin_0403(*x.core());renderer_required::destroy_core_plugin_0403(*y.core());
 }
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;auto h=owner->create_base_frame(f);check(bool(h),"THREAD_FRAME_BIRTH");bool refused=false;
  std::thread other([&]{RetailRendererFrameFailure q;auto result=owner->mark_dirty_with_identity(*h,q);refused=!result&&q.kind==RetailRendererFrameError::wrong_thread;});other.join();
  check(refused,"FOREIGN_THREAD_NAMED_REFUSAL");auto state=owner->observe(*h,f);check(state&&state->private_flags==0&&owner->dirty_roots(f)->empty(),"FOREIGN_THREAD_UNTOUCHED");++groups;
  renderer_required::destroy_core_plugin_0403(*x.core());
 }
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;auto h=owner->create_base_frame(f);check(h&&owner->destroy_leaf(*h,f),"DEAD_FRAME_RETIRED");
  check(!owner->mark_dirty_with_identity(*h,f)&&f.kind==RetailRendererFrameError::retired_frame,"DEAD_FRAME_NAMED_REFUSAL");++groups;
  renderer_required::destroy_core_plugin_0403(*x.core());
 }
 {
  std::shared_ptr<NativeRetailRendererFrames> retained;NativeRetailRendererFrameHandle h;std::weak_ptr<NativeRetailGameSession> session;
  {Fixture x(root);retained=x.module();RetailRendererFrameFailure f;auto created=retained->create_base_frame(f);check(bool(created),"SESSION_FRAME_BIRTH");h=*created;session=x.startup.game_session;}
  RetailRendererFrameFailure f;check(session.expired()&&!retained->mark_dirty_with_identity(h,f)&&f.kind==RetailRendererFrameError::retired,"REVOKED_SESSION_NAMED_REFUSAL");++groups;
 }
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;check(!owner->mark_dirty_with_identity({},f)&&f.kind==RetailRendererFrameError::invalid_handle,"EMPTY_HANDLE_NAMED_REFUSAL");++groups;
  renderer_required::destroy_core_plugin_0403(*x.core());
 }
 std::printf("CONNECTED_NORMAL_ERROR_LIFETIME_GROUPS %u\n",groups);
}

int main(int argc,char** argv)try{
 check(argc==3,"dataset/content arguments");std::ifstream input(argv[1]);check(bool(input),"dataset open");unsigned cases;input>>cases;
 for(unsigned test=0;test<cases;++test){
  unsigned n,selected,first,last;input>>n>>selected>>first>>last;check(n&&selected&&selected<=n,"dataset extents");
  std::vector<AdmissionFrameFields> fields(n);for(auto& f:fields)input>>f.flags>>f.root>>f.previous>>f.next>>f.queued;
  check(bool(input),"dataset bounds");Fixture fixture(argv[2]);auto owner=fixture.module();RetailRendererFrameFailure failure;
  std::vector<NativeRetailRendererFrameHandle> handles;for(unsigned i=0;i<n;++i){auto h=owner->create_base_frame(failure);check(bool(h),"actual production frame constructor");handles.push_back(*h);}
  for(unsigned i=0;i<n;++i)if(fields[i].root!=i+1){check(fields[i].root&&fields[i].root<=n,"constructed root extent");check(owner->add_child(handles[fields[i].root-1],handles[i],failure),"actual native parent/root construction");}
  check(NativeFrameAdmissionAdapter::seed(*owner,handles,fields,first,last,failure),"typed native effect graph import");
  auto returned=owner->mark_dirty_with_identity(handles[selected-1],failure);
  const bool identity=returned&&returned->same_identity(handles[selected-1]);
  auto snapshot=NativeFrameAdmissionAdapter::snapshot(*owner);auto effects=NativeFrameAdmissionAdapter::effects();
  std::printf("CASE %u %u %u %u %u %zu %zu\n",test,bool(returned),identity,snapshot.first,snapshot.last,snapshot.fields.size(),effects.size());
  for(const auto& f:snapshot.fields)std::printf("NODE %u %u %u %u %u\n",f.flags,f.root,f.previous,f.next,f.queued);
  for(const auto& e:effects)std::printf("WRITE %u %u %u\n",e.owner,e.field,e.value);
  NativeFrameAdmissionAdapter::disable();renderer_required::destroy_core_plugin_0403(*fixture.core());
 }
 connected_cases(argv[2]);return 0;
}catch(const std::exception& error){std::fprintf(stderr,"NATIVE_GRAPH_REFUSED %s\n",error.what());return 1;}
'''



def generated_source(source_path, out, variant):
    text=source_path.read_text()
    text=text.replace('#include "mka/retail_renderer_frames.hpp"','#include "mka/retail_renderer_frames.hpp"\n#include "frame_adapter.hpp"')
    anchor="NativeRetailRendererFrameObjectLink::~NativeRetailRendererFrameObjectLink()"
    gate.need(text.count(anchor)==1,"TRACE_RECORD_ANCHOR_CHANGED");text=text.replace(anchor,TRACE+"\n"+anchor)
    correct="root->dirty_next=dirty_first_;root->dirty_previous=nullptr;root->queued=true;"
    gate.need(text.count(correct)==1,"PROPOSED_SOURCE_ORDER_NOT_PRESENT")
    ordered=("root->dirty_previous=nullptr;admission_frame_trace::link(root,2,root->dirty_previous);root->dirty_next=dirty_first_;admission_frame_trace::link(root,1,root->dirty_next);" if variant=="plant_old_write_order" else "root->dirty_next=dirty_first_;admission_frame_trace::link(root,1,root->dirty_next);root->dirty_previous=nullptr;admission_frame_trace::link(root,2,root->dirty_previous);")
    replacements=[(correct,ordered+"root->queued=true;admission_frame_trace::scalar(root,9,root->queued);"),
     ("if(dirty_first_)dirty_first_->dirty_previous=root;else dirty_last_=root;","if(dirty_first_){dirty_first_->dirty_previous=root;admission_frame_trace::link(dirty_first_,2,root);}else{dirty_last_=root;admission_frame_trace::link(nullptr,2,root);}"),
     ("  dirty_first_=root;","  dirty_first_=root;admission_frame_trace::link(nullptr,1,root);"),
     ("root->flags=static_cast<std::uint8_t>(root->flags|3u);","root->flags=static_cast<std::uint8_t>(root->flags|3u);admission_frame_trace::scalar(root,3,root->flags);"),
     ("node->flags=static_cast<std::uint8_t>(node->flags|0x0cu);","" if variant=="plant_missing_flag" else "node->flags=static_cast<std::uint8_t>(node->flags|0x0cu);admission_frame_trace::scalar(node,4,node->flags);")]
    for old,new in replacements:gate.need(text.count(old)==1,"EXACT_PRODUCTION_TRACE_SITE_CHANGED",old);text=text.replace(old,new)
    if variant=="plant_root_identity":
        anchor="mark_record(node.get());return frame;";gate.need(text.count(anchor)==1,"TYPED_RETURN_SITE_CHANGED");text=text.replace(anchor,"mark_record(node.get());return handle(node->root);")
    text+=ADAPTER_SOURCE;target=out/(variant+".cpp");target.write_text(text);return target

def prepare_cases(capture_document, fork, out, evidence):
    specs = []
    entries = [r for r in capture_document["captures"] if r["kind"] == "direct_frame"]
    gate.need(entries, "DIRECT_CAPTURE_DENOMINATOR"); words = [str(len(entries))]
    original=mech.elf_reader((fork.parents[2]/"research/inputs/SLUS_214.10").read_bytes())
    for record in entries:
        cap_path = evidence.ref(record["capture"])
        cap = gate.parse_capture(cap_path.read_bytes())
        # Input documents identify files only. Recompute every graph/effect
        # from the complete authenticated bytes and fixed original words.
        selected=struct.unpack_from("<I",cap["before"]["cpu"],4*16)[0]
        graph=mech.frame_effect_graph(cap,selected,gate)
        replay=mech.source_replay_frame(cap,original,gate)
        gate.need(all(replay[k]for k in("ordered_low32_capture_stores_match","full_RAM_and_SPR_match","GPR_HI_LO_SA_bytes_match","returned_selected_frame_identity","exit_pc_matches")),"CAPTURE_ORIGINAL_WHOLE_REPLAY")
        addresses = sorted(int(r["address"], 16) for r in graph["records"])
        # Distinct actual native Frame owners cannot encode partial overlap of
        # source Frame storage. Same-owner identity aliases stay one record.
        gate.need(all(a+176<=b for a,b in zip(addresses,addresses[1:])),"UNBOUND_PARTIAL_FRAME_STORAGE_ALIAS")
        gate.need(all(a+176<=0x69f34c or a>=0x69f354 for a in addresses),"UNBOUND_FRAME_SENTINEL_STORAGE_ALIAS")
        ids = {address: i + 1 for i, address in enumerate(addresses)}
        selected = int(graph["selected_frame"], 16)
        ring = [int(s, 16) for s in graph["dirty_frames_in_order"]]
        def rd(at):
            return struct.unpack_from("<I", cap["before"]["ram"], at)[0]
        def linked(address):
            return 0 if address == 0x69f34c else ids[address - 8]
        fields = []
        for address in addresses:
            gate.need(rd(address + 160) in ids, "UNBOUND_NATIVE_GRAPH_ROOT")
            queued = address in ring
            # Nonqueued dirty linkage is unread by original/native mark_dirty;
            # retain it as an explicitly unimported dead input, never fabricate
            # a native pointer from stale original heap bytes.
            fields.append([cap["before"]["ram"][address + 3], ids[rd(address + 160)],
                           linked(rd(address + 12)) if queued else 0,
                           linked(rd(address + 8)) if queued else 0, int(queued)])
        words.append(" ".join(map(str, [len(addresses), ids[selected], ids[ring[0]] if ring else 0, ids[ring[-1]] if ring else 0])))
        words.extend(" ".join(map(str, f)) for f in fields)
        specs.append({"capture": record["capture"], "addresses": addresses, "ids": ids, "selected_id": ids[selected],
                      "source_writes": replay["writes"],
                      "source_graph": graph, "unimported": ["attached objects/plugins", "nonqueued unread linkage", "frame matrices/hierarchy fields unused by this leaf", "full native context/CPU ABI"]})
    dataset = out / "native_graph_cases.txt"
    dataset.write_text("\n".join(words) + "\n")
    return specs, dataset


def read_observations(path):
    rows, current = [], None
    for line in path.read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "CASE":
            values = list(map(int, fields[1:]));current = {"index": values[0], "success": values[1], "return_identity": values[2], "first": values[3], "last": values[4], "node_count": values[5], "event_count": values[6], "nodes": [], "events": []};rows.append(current)
        elif fields[0] == "NODE":
            current["nodes"].append(list(map(int, fields[1:])))
        elif fields[0] == "CONNECTED_NORMAL_ERROR_LIFETIME_GROUPS":
            continue
        elif fields[0] == "WRITE":
            current["events"].append(list(map(int, fields[1:])))
        else:
            raise gate.Refusal("NATIVE_UNEXPECTED_OUTPUT:" + line)
    return rows


def compare(specs, observations, evidence):
    gate.need(len(specs) == len(observations) == 56, "NATIVE_OBSERVATION_DENOMINATOR")
    results = []
    for spec, observed in zip(specs, observations):
        cap = gate.parse_capture(evidence.ref(spec["capture"]).read_bytes())
        addresses = spec["addresses"]
        events, extras = [], []
        for owner, field, value in observed["events"]:
            if field == 9:
                extras.append({"owner_id": owner, "field": "queued", "value": value, "mapping": "derived native dirty-ring membership bookkeeping; no direct original RAM byte"})
                continue
            gate.need(owner <= len(addresses) and value != 0xffffffff, "UNBOUND_NATIVE_TRACE_OWNER")
            address = addresses[owner - 1] if owner else 0x69f34c
            if field in (1, 2):
                gate.need(value <= len(addresses), "UNBOUND_NATIVE_LINK_ID")
                value = addresses[value - 1] + 8 if value else 0x69f34c
                address += (8 if field == 1 else 12) if owner else (0 if field == 1 else 4)
                width = 4
            else:
                gate.need(owner and field in (3, 4), "UNKNOWN_NATIVE_FIELD")
                address += 3;width = 1
            events.append({"address": address, "width": width, "value": value})
        original = [{k: w[k] for k in ("address", "width", "value")} for w in spec["source_writes"]]
        projected = bytearray(cap["before"]["ram"])
        for event in events:
            projected[event["address"]:event["address"] + event["width"]] = event["value"].to_bytes(event["width"], "little")
        results.append({"capture": spec["capture"], "native_constructed_frames": len(addresses),
                        "typed_input_alias_selected_root_same_handle": True,
                        "native_success": bool(observed["success"]), "typed_adapter_return_identity": bool(observed["return_identity"]),
                        "ordered_mapped_native_writes_match": events == original,
                        "full_source_RAM_projection_match": bytes(projected) == cap["after"]["ram"],
                        "source_SPR_unchanged_and_native_has_no_SPR": cap["before"]["spr"] == cap["after"]["spr"],
                        "native_logical_writes": events, "original_writes": original,
                        "native_additional_effects": extras, "native_snapshot": observed,
                        "unimported_original_state": spec["unimported"],
                        "native_admission": False})
    return {"cases": len(results), "typed_return_identity_matches": sum(r["typed_adapter_return_identity"] for r in results),
            "ordered_native_effect_matches": sum(r["ordered_mapped_native_writes_match"] for r in results),
            "full_source_RAM_projection_matches": sum(r["full_source_RAM_projection_match"] for r in results),
            "native_additional_bookkeeping_effects": sum(len(r["native_additional_effects"]) for r in results), "results": results}



def make_constructed_cases(specs,dataset,fork,out,evidence):
    original=mech.elf_reader((fork.parents[2]/"research/inputs/SLUS_214.10").read_bytes())
    lines=dataset.read_text().splitlines()[1:]
    for distinct in (False,True):
      for root_flags in (0,3,15,0xa0,0xa3,0xff):
       for neighbor_count in (0,1,2):
        addresses=[0x10000,0x10200,0x10400,0x10600] if distinct else [0x10000,0x10400,0x10600]
        root=addresses[0];selected=addresses[1]if distinct else root
        neighbors=addresses[2:2+neighbor_count]if distinct else addresses[1:1+neighbor_count]
        ring=list(neighbors)
        if root_flags&3:ring.insert(min(1,len(ring)),root)
        ram=bytearray(32<<20);cpu=bytearray(1456)
        struct.pack_into("<Q",cpu,4*16,selected);struct.pack_into("<Q",cpu,29*16,0x1ff0000);struct.pack_into("<Q",cpu,31*16,0x200008)
        def write(at,value):struct.pack_into("<I",ram,at,value)
        for at in addresses:write(at+160,at);ram[at+3]=3 if at in ring else 0
        write(selected+160,root);ram[root+3]=root_flags
        if distinct:ram[selected+3]=(0,1,3,0x40,0x8c,0xf0)[neighbor_count+3*(root_flags&3!=0)]
        sentinel=0x69f34c;nodes=[at+8 for at in ring]
        write(sentinel,nodes[0]if nodes else sentinel);write(sentinel+4,nodes[-1]if nodes else sentinel)
        for index,node in enumerate(nodes):write(node,nodes[index+1]if index+1<len(nodes)else sentinel);write(node+4,nodes[index-1]if index else sentinel)
        before=bytes(ram);cap={"before":{"cpu":bytes(cpu),"ram":before,"spr":bytes(16384)},"after":{"cpu":bytes(cpu),"ram":before,"spr":bytes(16384)},"stores":[]}
        replay=mech.source_replay_frame(cap,original,gate)
        expected=bytearray(before)
        for event in replay["writes"]:expected[event["address"]:event["address"]+event["width"]]=event["value"].to_bytes(event["width"],"little")
        ids={at:i+1 for i,at in enumerate(addresses)}
        def link(value):return 0 if value==sentinel else ids[value-8]
        fields=[]
        for at in addresses:
            queued=at in ring
            fields.append([before[at+3],ids[struct.unpack_from("<I",before,at+160)[0]],link(struct.unpack_from("<I",before,at+12)[0])if queued else 0,link(struct.unpack_from("<I",before,at+8)[0])if queued else 0,int(queued)])
        lines.append(" ".join(map(str,[len(addresses),ids[selected],ids[ring[0]]if ring else 0,ids[ring[-1]]if ring else 0])));lines.extend(" ".join(map(str,f))for f in fields)
        specs.append({"scope":"constructed_original_word_leaf","label":f"distinct{int(distinct)}_flags{root_flags:02x}_neighbors{neighbor_count}","addresses":addresses,"selected_id":ids[selected],"source_writes":replay["writes"],"before_sparse":[[i,byte]for at in addresses for i,byte in enumerate(before[at:at+176],at)if byte]+[[i,byte]for i,byte in enumerate(before[sentinel:sentinel+8],sentinel)if byte],"expected_RAM_sha256":hashlib.sha256(expected).hexdigest(),"unimported":[],"source_graph":{"self_root":not distinct}})
    dataset.write_text(str(len(specs))+"\n"+"\n".join(lines)+"\n")


def compare_all(specs,observations,evidence):
    gate.need(len(specs)==len(observations),"NATIVE_OBSERVATION_DENOMINATOR");results=[]
    for spec,observed in zip(specs,observations):
        if "capture"in spec:
            cap=gate.parse_capture(evidence.ref(spec["capture"]).read_bytes());before=cap["before"]["ram"];expected_sha=hashlib.sha256(cap["after"]["ram"]).hexdigest();scope="actual_game_capture"
        else:
            ram=bytearray(32<<20)
            for offset,value in spec["before_sparse"]:ram[offset]=value
            before=bytes(ram);expected_sha=spec["expected_RAM_sha256"];scope=spec["scope"]
        addresses=spec["addresses"];events=[];extras=[]
        for owner,field,value in observed["events"]:
            if field==9:extras.append({"owner_id":owner,"field":"queued","value":value});continue
            gate.need(owner<=len(addresses)and value!=0xffffffff,"UNBOUND_NATIVE_TRACE_OWNER")
            address=addresses[owner-1]if owner else 0x69f34c
            if field in(1,2):
                gate.need(value<=len(addresses),"UNBOUND_NATIVE_LINK_ID");value=addresses[value-1]+8 if value else 0x69f34c;address+=(8 if field==1 else 12)if owner else(0 if field==1 else 4);width=4
            else:gate.need(owner and field in(3,4),"UNKNOWN_NATIVE_FIELD");address+=3;width=1
            events.append({"address":address,"width":width,"value":value})
        projected=bytearray(before)
        for event in events:projected[event["address"]:event["address"]+event["width"]]=event["value"].to_bytes(event["width"],"little")
        source=[{k:event[k]for k in("address","width","value")}for event in spec["source_writes"]]
        results.append({"scope":scope,"label":spec.get("label"),"capture":spec.get("capture"),"typed_production_return_identity":bool(observed["return_identity"]),"ordered_native_footprint_matches":events==source,"all_RAM_bytes_outside_and_inside_projected_footprint_match":hashlib.sha256(projected).hexdigest()==expected_sha,"native_additional_queued_effects":extras,"original_writes":source,"native_writes":events,"selected_root_alias":spec["source_graph"]["self_root"]})
    return {"actual_capture_cases":sum(r["scope"]=="actual_game_capture"for r in results),"constructed_cases":sum(r["scope"]!="actual_game_capture"for r in results),"actual_ordered_matches":sum(r["scope"]=="actual_game_capture"and r["ordered_native_footprint_matches"]for r in results),"constructed_ordered_matches":sum(r["scope"]!="actual_game_capture"and r["ordered_native_footprint_matches"]for r in results),"typed_identity_matches":sum(r["typed_production_return_identity"]for r in results),"source_RAM_projection_matches":sum(r["all_RAM_bytes_outside_and_inside_projected_footprint_match"]for r in results),"results":results}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in("fork","build-reference","capture-evidence","compiler","out"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--production-cpp",type=Path,help="Optional proposal; default is the actual canonical production source")
    ap.add_argument("--production-header",type=Path,help="Optional proposal; default is the actual canonical production header")
    ap.add_argument("--additional-capture",type=Path,action="append",default=[],help="Fresh source-bound PS2CAP01 witness; origin is verified independently by frame_leaf_gate")
    args=ap.parse_args();out,fork,build=args.out.resolve(),args.fork.resolve(),args.build_reference.resolve();args.production_cpp=args.production_cpp or fork/"runtime/src/native/retail_renderer_frames.cpp";args.production_header=args.production_header or fork/"runtime/include/mka/retail_renderer_frames.hpp";gate.need(out.drive.lower()=="d:","OUTPUT_NOT_D");out.mkdir(parents=True,exist_ok=False)
    for path in(out/"temp",out/"content",out/"include/mka"):path.mkdir(parents=True,exist_ok=True)
    evidence=gate.Evidence();evidence.pin(__file__);evidence.pin(mech.__file__);evidence.pin(gate.__file__);evidence.pin(args.compiler);evidence.pin(args.production_cpp);evidence.pin(args.production_header)
    captures=evidence.obj(args.capture_evidence)
    original=mech.elf_reader((fork.parents[2]/"research/inputs/SLUS_214.10").read_bytes())
    for extra in args.additional_capture:
        ref=evidence.pin(extra);cap=gate.parse_capture(extra.read_bytes());gate.need(cap["pc"]==0x1a7510,"ADDITIONAL_CAPTURE_TARGET")
        selected=struct.unpack_from("<I",cap["before"]["cpu"],4*16)[0]
        replay=mech.source_replay_frame(cap,original,gate)
        gate.need(all(replay[k]for k in("ordered_low32_capture_stores_match","full_RAM_and_SPR_match","GPR_HI_LO_SA_bytes_match","returned_selected_frame_identity","exit_pc_matches")),"ADDITIONAL_CAPTURE_ORIGINAL_WHOLE_REPLAY")
        captures["captures"].append({"kind":"direct_frame","capture":ref,"effect_graph":mech.frame_effect_graph(cap,selected,gate),"original_word_replay":replay})
    specs,dataset=prepare_cases(captures,fork,out,evidence);actual_count=len(specs);make_constructed_cases(specs,dataset,fork,out,evidence)
    header_text=args.production_header.read_text();anchor=" friend class NativeRetailRendererCore;";gate.need(header_text.count(anchor)==1,"FRIEND_SEAM_ANCHOR_CHANGED");(out/"include/mka/retail_renderer_frames.hpp").write_text(header_text.replace(anchor,anchor+"\n friend class NativeFrameAdmissionAdapter;"));(out/"frame_adapter.hpp").write_text(ADAPTER_HEADER)
    fixture=fork/"tests/test_retail_renderer_frames.cpp";fixture_text=fixture.read_text();evidence.pin(fixture);head=fixture_text[:fixture_text.index("NativeRetailRendererFrameHandle create(")]+"\n}\n";head=head.replace('"../runtime/src/native/retail_main_control.hpp"','"'+(fork/"runtime/src/native/retail_main_control.hpp").as_posix()+'"');harness=out/"native_graph.cpp";harness.write_text(head+MAIN)
    ninja=build/"build.ninja";raw=ninja.read_text();(out/"build.ninja.snapshot").write_bytes(ninja.read_bytes());evidence.pin(out/"build.ninja.snapshot");start=raw.index("build test_native_retail_renderer_frames.exe:");link=next(line.strip().split(" = ",1)[1]for line in raw[start:].splitlines()if line.strip().startswith("LINK_LIBRARIES ="));libraries=[item if item.startswith("-")else str((build/item).resolve())for item in shlex.split(link)]
    # Retain the exact linked artifacts. Subsequent independent shared builds
    # must not silently change an already measured diagnostic executable seal.
    snapshot=out/"linked_archives";snapshot.mkdir();saved={}
    for index,lib in enumerate(libraries):
        if lib.startswith("-"):continue
        origin=Path(lib);target=snapshot/origin.name
        if origin.name in saved:gate.need(saved[origin.name]==gate.sha(origin),"LINK_ARCHIVE_BASENAME_COLLISION")
        else:shutil.copyfile(origin,target);saved[origin.name]=gate.sha(origin);evidence.pin(target)
        libraries[index]=str(target)
    start=raw.index("build CMakeFiles/test_native_retail_renderer_frames.dir/tests/test_retail_renderer_frames.cpp.obj:");line=next(line.strip().split(" = ",1)[1]for line in raw[start:].splitlines()if line.strip().startswith("INCLUDES ="));includes=[out/"include",out,fork/"runtime/include",fork/"runtime/src"]+[Path(item[2:])for item in shlex.split(line)if item.startswith("-I")]
    for path in(fork/"runtime/include").rglob("*.hpp"):evidence.pin(path)
    dll=fork/"third_party/sdl2/bin/SDL2.dll";evidence.pin(dll);shutil.copyfile(dll,out/"SDL2.dll")
    env=dict(os.environ,TEMP=str(out/"temp"),TMP=str(out/"temp"),TMPDIR=str(out/"temp"),CLANG_MODULE_CACHE_PATH=str(out/"temp/modules"),PYTHONDONTWRITEBYTECODE="1")
    commands=[];variants={}
    for name,expected in(("actual_typed_production_API",0),("plant_old_write_order",0),("plant_missing_flag",1),("plant_root_identity",1)):
        source=generated_source(args.production_cpp,out,name);binary=out/(name+".exe");argv=[args.compiler,"-std=c++20","-O1","-mavx2","-ffp-contract=off","-static-libgcc","-static-libstdc++",*["-I"+str(p)for p in includes],harness,source,*libraries,"-o",binary]
        _,command=mech.run_process(argv,out,"compile_"+name,evidence,env);commands.append(command);evidence.pin(source);evidence.pin(binary)
        output,command=mech.run_process([binary,dataset,out/"content"],out,name,evidence,env,expected_exit=expected);commands.append(command)
        observations=read_observations(output);variants[name]=compare_all(specs,observations,evidence);variants[name]["connected_suite_passed"]="CONNECTED_NORMAL_ERROR_LIFETIME_GROUPS 7"in output.read_text()
        print(name,{k:v for k,v in variants[name].items()if k!="results"},flush=True)
    good=variants["actual_typed_production_API"];gate.need(good["actual_ordered_matches"]==actual_count and good["constructed_ordered_matches"]==36 and good["typed_identity_matches"]==len(specs) and good["source_RAM_projection_matches"]==len(specs) and good["connected_suite_passed"],"ACTUAL_PRODUCTION_API_COMPONENT_FAILED")
    gate.need(variants["plant_old_write_order"]["constructed_ordered_matches"]<36 and variants["plant_missing_flag"]["actual_ordered_matches"]==0 and variants["plant_root_identity"]["typed_identity_matches"]<len(specs),"NATIVE_ADVERSARIAL_PLANT_NOT_REJECTED")
    for path in(harness,dataset,out/"frame_adapter.hpp",out/"include/mka/retail_renderer_frames.hpp"):evidence.pin(path)
    canonical=(fork/"runtime/src/native/retail_renderer_frames.cpp").read_text()==args.production_cpp.read_text()and(fork/"runtime/include/mka/retail_renderer_frames.hpp").read_text()==args.production_header.read_text()
    result={"schema":"mkar.actual-native-frame-leaf-admission/v1","status":"ACTUAL_TYPED_API_FOOTPRINT_COMPONENT_PASS_NATIVE_ADMISSION_OPEN","source_is_canonical":canonical,"variants":variants,"commands":commands,"inputs":dict(sorted(evidence.inputs.items())),"diagnostic_scope":"Friend seam seeds only source-proved flags/root/dirty links and derived queued membership on actual production Frame owners. Actual public typed API supplies return identity; actual bool wrapper/owner/thread/session/root paths execute. No object/hierarchy/matrix/plugin import is claimed or required by the leaf footprint.","remaining":["Canonical production ABI/order adoption and its connected CMake verification"if not canonical else"Current canonical adoption is byte-bound; publication remains independent","Complete actual caller/return/context and ownership/lifetime proof admitted by existing Tier4 verifier; component facts cannot self-certify native credit","Historical capture producer/build provenance and every existing full per-function admission gate remain required"],"new_native_admissible_members":[],"native_credit_delta":0}
    gate.json_write(out/"FRAME_ADMISSION_RECEIPT.json",result);return 0

if __name__=="__main__":raise SystemExit(main())
