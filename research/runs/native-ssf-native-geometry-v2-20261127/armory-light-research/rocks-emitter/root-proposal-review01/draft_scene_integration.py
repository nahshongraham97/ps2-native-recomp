import pathlib,difflib,json,hashlib
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130'); F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp'); O=E/'root-proposal'
files=['runtime/include/mka/retail_scene_owners.hpp','runtime/src/native/retail_first_scene_continuations.cpp']; before={n:(F/n).read_text() for n in files}; changes={}
s=before[files[0]].replace('class NativeRetailArmoryRockRenderOwner;','class NativeRetailArmoryRockRenderOwner;\nclass NativeRetailArmoryRockSmokeOwner;\nclass NativeRetailArmoryRocksSceneRegistration;\nclass NativeRetailArmoryRocksEmitter;')
s=s.replace('    std::shared_ptr<NativeRetailArmoryRockRenderOwner> armory_rocks_render;','    std::shared_ptr<NativeRetailArmoryRockRenderOwner> armory_rocks_render;\n    std::shared_ptr<NativeRetailArmoryRockSmokeOwner> armory_rocks_smoke;\n    // Retire actual registration/task references before orphan resources.\n    // These fields do not install a global FX cadence or default groups.\n    std::shared_ptr<NativeRetailArmoryRocksSceneRegistration> armory_rocks_registration;\n    std::shared_ptr<NativeRetailArmoryRocksEmitter> armory_rocks_emitter;')
changes[files[0]]=s
s=before[files[1]].replace('#include "mka/retail_armory_rocks_render.hpp"','#include "mka/retail_armory_rocks_render.hpp"\n#include "mka/retail_armory_rocks_smoke.hpp"\n#include "mka/retail_armory_rocks_emitter.hpp"').replace('#include <new>','#include <new>\n#include <cstdio>\n#include <exception>')
s=s.replace('NativeRetailSceneOwners::~NativeRetailSceneOwners() noexcept {','''NativeRetailSceneOwners::~NativeRetailSceneOwners() noexcept {
    // Explicit125D60 retains this Scene on refusal. Last-reference destruction
    // is best effort only; callers must not drop a borrowed cleanup journal.
    if (armory_rocks_registration) {
        try {
            RetailArmoryRocksEmitterFailure failure;
            if (!armory_rocks_registration->retire(failure))
                std::fprintf(stderr,"native Scene rock registration cleanup refused: %s\\n",failure.operation);
        } catch (const std::exception& failure) {
            std::fprintf(stderr,"native Scene rock registration cleanup threw: %s\\n",failure.what());
        } catch (...) {
            std::fputs("native Scene rock registration cleanup transferred or threw\\n",stderr);
        }
    }
    armory_rocks_registration.reset();
    if (armory_rocks_emitter) {
        try {
            RetailArmoryRocksEmitterFailure failure;
            if (!armory_rocks_emitter->retire_task(failure))
                std::fprintf(stderr,"native Scene orphan rock task cleanup refused: %s\\n",failure.operation);
        } catch (...) {
            std::fputs("native Scene orphan rock task cleanup transferred or threw\\n",stderr);
        }
    }
    armory_rocks_emitter.reset();
    if (armory_rocks_smoke) {
        RetailArmoryRockSmokeFailure failure;
        if (!armory_rocks_smoke->retire(failure))
            std::fprintf(stderr,"native Scene orphan smoke cleanup refused: %s\\n",failure.operation);
    }
    armory_rocks_smoke.reset();''')
old='''    // Close the Background-owned rock journal while its actual modules still
    // live. A submission borrow/cleanup refusal retains the scene for retry.
    if(main.scene && main.scene->armory_rocks_render) {'''
new='''    // Source registration/task revocation comes FIRST, while all actual
    // modules and the shared Background journal still live. Any refusal or
    // nonlocal transfer leaves Main's strong Scene owner available for retry.
    if(main.scene && main.scene->armory_rocks_registration) {
        RetailArmoryRocksEmitterFailure failure;
        if(!main.scene->armory_rocks_registration->retire(failure)) {
            f={StartupError::memory_owners,failure.operation};return false;
        }
    }
    // Orphan task/resource fields also cover failed construction before the
    // registration was published. Each successful close is idempotent.
    if(main.scene && main.scene->armory_rocks_emitter) {
        RetailArmoryRocksEmitterFailure failure;
        if(!main.scene->armory_rocks_emitter->retire_task(failure)) {
            f={StartupError::memory_owners,failure.operation};return false;
        }
    }
    if(main.scene && main.scene->armory_rocks_smoke) {
        RetailArmoryRockSmokeFailure failure;
        if(!main.scene->armory_rocks_smoke->retire(failure)) {
            f={StartupError::memory_owners,failure.operation};return false;
        }
    }
    if(main.scene && main.scene->armory_rocks_render) {'''
assert old in s;s=s.replace(old,new);changes[files[1]]=s
patch=''
for n,s in changes.items():
 p=O/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,newline='\n');patch+=''.join(difflib.unified_diff(before[n].splitlines(True),s.splitlines(True),fromfile='a/'+n,tofile='b/'+n))
(E/'root-proposal-review01/SCENE_INTEGRATION.patch').write_text(patch,newline='\n')
meta={'scope':'D-only exact patch to current canonical Scene header and continuations. Registration first, orphan task/smoke/render, then unchanged existing light/GPU/shared-journal/camera/World teardown. No cadence/newgroups/default effect provider.','canonical_base':[{'path':str(F/n),'sha256':hashlib.sha256((F/n).read_bytes()).hexdigest()}for n in files],'proposal':[{'path':str(O/n),'sha256':hashlib.sha256((O/n).read_bytes()).hexdigest()}for n in files]}
(E/'root-proposal-review01/SCENE_INTEGRATION_BASE.json').write_text(json.dumps(meta,indent=2)+'\n')
