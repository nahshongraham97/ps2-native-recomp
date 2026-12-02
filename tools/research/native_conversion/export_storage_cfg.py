"""Export the existing typed_v2 CFG/decoder facts, not a new word-window decoder."""
import argparse,csv,json,os,subprocess,time
from pathlib import Path
if __package__:
    from . import native_storage_contracts as n
else:
    import native_storage_contracts as n

CPP=r'''
#include "@FORK@/recomp/native_typed_v2.cpp"
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
using namespace recomp;
using namespace recomp::typed_v2;
std::string hex32(std::uint32_t x){return std::format("{:08x}",x);}
void output_insn(std::ostream& out,const Insn& i){
 out<<"{\"pc\":\""<<hex32(i.pc)<<"\",\"op\":\""<<name(i.op)<<"\",\"rs\":"<<i.rs()<<",\"rt\":"<<i.rt()<<",\"rd\":"<<i.rd()
    <<",\"sa\":"<<i.sa()<<",\"simm\":"<<i.simm()<<",\"uimm\":"<<i.uimm()<<",\"dst\":"<<insn_dst_gpr(i)
    <<",\"flow\":"<<int(flow(i.op))<<",\"load\":"<<(is_mem_load(i.op)?"true":"false")<<",\"store\":"<<(is_mem_store(i.op)?"true":"false")
    <<",\"width\":"<<mem_width_bytes(i.op)<<"}";
}
int main(int argc,char** argv){
 if(argc!=4)return 2;
 std::ifstream in(argv[1],std::ios::binary);std::vector<std::uint8_t> data(std::istreambuf_iterator<char>(in),{});
 if(sha256_hex(data)!="@ELFSHA@")return 3;
 const auto image=ElfImage::parse(data);if(!image)return 4;
 std::ifstream entries_file(argv[2]);std::vector<std::uint32_t> entries;std::uint32_t address;
 while(entries_file>>std::hex>>address)entries.push_back(address);
 std::unordered_set<std::uint32_t> all(entries.begin(),entries.end());
 std::unordered_map<std::uint32_t,CalleeSpec> call_shapes;
 for(auto a:entries)call_shapes.emplace(a,CalleeSpec{a,"catalogue_call_shape_only",{},ReturnKind::none_void,0,false});
 std::ofstream out(argv[3]);std::size_t passed=0,refused=0;
 for(auto entry:entries){
  FunctionSpec spec;spec.native_name="cfg_"+hex32(entry);spec.source_entry=entry;spec.source_gp=0x6540f0u;
  spec.shared_callees=&call_shapes;spec.all_function_entries=&all;
  FailureV2 failure;auto cfg=build_cfg(*image,data,spec,failure);
  out<<"{\"address\":\""<<hex32(entry)<<"\"";
  if(!cfg){++refused;out<<",\"status\":\"refused\",\"pc\":\""<<hex32(failure.pc)<<"\",\"kind\":\""<<error_kind_name(failure.kind)<<"\",\"detail\":"<<std::quoted(failure.detail)<<"}\n";continue;}
  ++passed;out<<",\"status\":\"cfg_complete_under_catalogue_call_shapes\",\"instruction_count\":"<<cfg->insn_count<<",\"blocks\":[";
  bool first_block=true;
  for(const auto& b:cfg->blocks){
   if(!first_block)out<<",";first_block=false;
   out<<"{\"start\":\""<<hex32(b.start_pc)<<"\",\"returns\":"<<(b.returns?"true":"false")<<",\"calls\":"<<(b.calls?"true":"false")
      <<",\"is_switch\":"<<(b.is_switch?"true":"false")<<",\"taken\":"<<(b.has_taken?std::quoted(hex32(b.taken_pc)):std::quoted(std::string{}))
      <<",\"fall\":"<<(b.has_fall?std::quoted(hex32(b.fall_pc)):std::quoted(std::string{}))<<",\"callee\":\""<<(b.calls?hex32(b.taken_pc):std::string{})<<"\",\"switch_targets\":[";
   bool first=true;for(auto t:b.switch_targets){if(!first)out<<",";first=false;out<<std::quoted(hex32(t));}out<<"],\"body\":[";
   first=true;for(const auto& i:b.body){if(!first)out<<",";first=false;output_insn(out,i);}out<<"],\"term\":";
   if(b.term)output_insn(out,*b.term);else out<<"null";out<<",\"delay\":";if(b.delay)output_insn(out,*b.delay);else out<<"null";out<<"}";
  }
  out<<"]}\n";
 }
 std::cout<<"{\"catalogue_rows\":"<<entries.size()<<",\"cfg_complete\":"<<passed<<",\"cfg_refused\":"<<refused<<"}\n";
 return out.good()?0:5;
}
'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--parent',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();n.require(out.drive.lower()=='d:','output_not_on_D_drive');out.mkdir(parents=True,exist_ok=True)
 fork=a.parent/'external/forks/ps2-native-recomp';elf=a.parent/'research/inputs/SLUS_214.10'
 source=out/'storage_cfg_export.cpp';source.write_text(CPP.replace('@FORK@',fork.as_posix()).replace('@ELFSHA@',n.ELF_SHA))
 csv_path=fork/'research/ledger/functions.csv';entries=out/'catalogue_entries.txt'
 rows=list(csv.DictReader(csv_path.open()));addresses=sorted({int(r['address'],16)for r in rows if r['module']=='SLUS_214.10'})
 entries.write_text(''.join(f'{x:08x}\n'for x in addresses))
 compiler=a.parent.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
 env=os.environ.copy();env.update(TEMP=str(out/'temp'),TMP=str(out/'temp'));(out/'temp').mkdir(exist_ok=True)
 commands=[]
 for name,argv in [('compile',[str(compiler),'-std=c++20','-O1','-static','-Wall','-Wextra','-Werror','-I',str(fork/'recomp'),str(source),str(fork/'recomp/native_closure_codegen.cpp'),str(fork/'recomp/r5900.cpp'),str(fork/'recomp/snr2.cpp'),str(fork/'recomp/elf.cpp'),'-I',str(fork/'runtime/include'),'-o',str(out/'storage_cfg_export.exe')]),
                   ('export',[str(out/'storage_cfg_export.exe'),str(elf),str(entries),str(out/'storage_cfg.jsonl')])]:
  start=time.monotonic();r=subprocess.run(argv,capture_output=True,text=True,env=env);log=out/(name+'.log');log.write_text(r.stdout+r.stderr)
  commands.append(dict(name=name,argv=argv,exit_code=r.returncode,elapsed_seconds=time.monotonic()-start,log=n.pin(log)))
  if r.returncode:
   print(r.stdout+r.stderr);break
 inputs=[n.pin(x)for x in [__file__,source,compiler,elf,csv_path,fork/'recomp/native_typed_v2.cpp',fork/'recomp/native_typed_v2.hpp',fork/'recomp/r5900.hpp',fork/'recomp/r5900.cpp',fork/'recomp/native_closure_codegen.cpp',fork/'recomp/snr2.cpp',fork/'recomp/snr2.hpp',fork/'recomp/elf.cpp',fork/'recomp/elf.hpp',fork/'runtime/include/ps2/os.hpp']]
 receipt=dict(schema='mkar.native-storage-cfg-export/v1',inputs=inputs,commands=commands,
              status='PASS'if len(commands)==2 and commands[-1]['exit_code']==0 else 'REFUSED',
              scope='Existing typed_v2 decoder/CFG only; catalogue callees authorize call shape, never semantics. Unsupported CFG rows explicitly refused.')
 if receipt['status']=='PASS':receipt['output']=n.pin(out/'storage_cfg.jsonl');print((out/'export.log').read_text())
 n.write_json(out/'storage_cfg_receipt.json',receipt)
 raise SystemExit(0 if receipt['status']=='PASS'else 1)
if __name__=='__main__':main()
