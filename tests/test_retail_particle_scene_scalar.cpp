#include "mka/retail_game_session.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_movie_controller.hpp"
#include "native_retail_startup.hpp"
#include <algorithm>
#include <array>
#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <thread>
#include <string_view>
#include <charconv>
#include <fstream>
#include <set>
#include <sstream>
#include <string>
#include <vector>

// Source-proved bounded component: no physical controller, GPU, clock or game launch.
using namespace mka::retail;
namespace {
std::size_t checks{};
void check(bool value,const char* message) {
    ++checks;
    if(!value) throw std::runtime_error(message);
}
struct ReferenceRow { std::uint64_t id;std::uint32_t input,initial_published,output; };
std::uint32_t reference_word(const std::string& word) {
    check(word.size()==8&&word.find_first_not_of("0123456789abcdef")==std::string::npos,
          "retained-AOT reference requires exact lowercase32bit word");
    std::uint32_t value{};const auto result=std::from_chars(word.data(),word.data()+word.size(),value,16);
    check(result.ec==std::errc{}&&result.ptr==word.data()+word.size(),"retained-AOT reference word parse");return value;
}
std::vector<ReferenceRow> read_reference(const std::filesystem::path& path) {
    std::ifstream file(path);check(file.is_open(),"required retained-AOT reference file missing");
    std::string line;check(bool(std::getline(file,line))&&line=="id\tinput_raw\tinitial_published_raw\texpected_output_raw",
          "retained-AOT reference schema");
    std::vector<ReferenceRow> rows;std::set<std::uint64_t> ids;
    while(std::getline(file,line)) {
        std::istringstream fields(line);std::string id,input,initial,output,extra;
        check(bool(fields>>id>>input>>initial>>output)&&!(fields>>extra),"retained-AOT reference requires exactly4fields");
        std::uint64_t number{};const auto result=std::from_chars(id.data(),id.data()+id.size(),number);
        check(result.ec==std::errc{}&&result.ptr==id.data()+id.size()&&ids.insert(number).second,
              "retained-AOT reference unique unsigned row identity");
        rows.push_back({number,reference_word(input),reference_word(initial),reference_word(output)});
    }
    check(file.eof()&&rows.size()==2128,"complete retained-AOT constructed reference cohort required");return rows;
}
std::uint32_t current(const NativeRetailGameSession& s) {
    RetailGameSessionFailure f;
    const auto v=s.current_scene_scalar(f);
    check(v.has_value()&&f.kind==RetailGameSessionError::none,"current scalar native observation");
    return v->bits;
}
std::uint32_t published(const NativeRetailGameSession& s) {
    RetailGameSessionFailure f;
    const auto v=s.published_particle_scene_scalar(f);
    check(v.has_value()&&f.kind==RetailGameSessionError::none,"particle scalar native observation");
    return v->bits;
}
}
int main(int argc,char** argv) try {
    check(argc==3,"requires native content directory and explicit retained-AOT reference");
    const auto reference=read_reference(std::filesystem::path(argv[2]));
    mka::content::ContentVolumeFailure vf;
    auto volume=mka::content::NativeContentVolume::open(std::filesystem::path(argv[1]),vf);
    check(volume.has_value(),"read-only native content directory");
    NativeRetailStartupState startup(std::move(*volume),{});
    StartupFailure f;
    check(initialize_native_retail_game_session(startup,f),"actual Session birth");
    const auto session=startup.game_session;
    mka::input::ControllerInput samples;
    NativeRetailMainState main(startup,samples);
    std::cout<<"NATIVE_RETAIL_PARTICLE_SCALAR_READY\n"<<std::flush;
    check(current(*session)==0&&published(*session)==0,"two distinct loader-zero scalar births");

    // Goldens follow LWC1/MOV.S/SWC1 word transfers, with no arithmetic.
    constexpr std::array<std::uint32_t,14> words={0,0x80000000u,0x3f800000u,
        0x3f000000u,0x3f99999au,0x7f800000u,0xff800000u,0x7fc12345u,
        0xffc54321u,0x7f812345u,1,0x80000001u,0x00800000u,0x7f7fffffu};
    RetailGameSessionFailure sf;
    std::uint32_t last=0;
    clear_placeholder_telemetry();
    record_placeholder_hit(99,"independent constructed telemetry",7);
    for(const auto value:words) {
        check(session->store_current_scene_scalar_from_source({value},sf),"explicit source scalar storage leaf");
        check(current(*session)==value&&published(*session)==last,"current write preserves prior publication");
        check(main_binding::service_retail_frame_input(main,f)&&f.kind==StartupError::none,
              "actual Main210570 publishes current scene word");
        check(published(*session)==value,"source word survives complete selected Main body");
        last=value;
    }
    for(const auto& row:reference) {
        check(session->store_current_scene_scalar_from_source({row.initial_published},sf)&&
              session->publish_particle_scene_scalar_from_210570(sf)&&published(*session)==row.initial_published,
              "independent AOT case seeds its distinct prior publication");
        check(session->store_current_scene_scalar_from_source({row.input},sf)&&
              current(*session)==row.input&&published(*session)==row.initial_published,
              "independent AOT case preserves old publication before Main");
        check(main_binding::service_retail_frame_input(main,f)&&published(*session)==row.output,
              "actual Main raw publication matches independently retained-AOT output");
    }
    check(placeholder_telemetry_log().size()==1&&placeholder_telemetry_log()[0].placeholder_id==99,
          "implemented210570 does not record placeholder18 or clear unrelated telemetry");

    check(session->refresh_game_step_from_122ad0(sf),"independent material delta producer");
    auto step=session->game_step(sf);
    const auto delta=step?step->snapshot(sf.game_step):std::nullopt;
    check(delta&&delta->material.value.bits==0x3f800000u,"independent source game delta is one");
    check(session->store_current_scene_scalar_from_source({0x3e800000u},sf)&&
          main_binding::service_retail_frame_input(main,f)&&published(*session)==0x3e800000u,
          "210570 publishes scene quarter instead of material delta one");
    check(session->clear_game_step_from_17a9a0(sf)&&current(*session)==0x3e800000u&&
          published(*session)==0x3e800000u,"material delta clear leaves both scene values intact");
    check(session->store_current_scene_scalar_from_source({0},sf)&&
          published(*session)==0x3e800000u,"scene initialization storage clear does not bypass publication order");
    check(main_binding::service_retail_frame_input(main,f)&&published(*session)==0,
          "next actual210570 publishes source scene clear");

    auto other=NativeRetailGameSession::create(sf);
    check(other&&other->store_current_scene_scalar_from_source({0x40400000u},sf)&&
          other->publish_particle_scene_scalar_from_210570(sf)&&published(*other)==0x40400000u&&
          published(*session)==0,"persistent Session identities have independent scene values");
    check(session->store_current_scene_scalar_from_source({0x40000000u},sf)&&
          main_binding::service_retail_frame_input(main,f),"prepare guarded publication");
    bool foreign=true;
    std::thread worker([&] {
        RetailGameSessionFailure failure;
        foreign=foreign&&!session->current_scene_scalar(failure)&&failure.kind==RetailGameSessionError::wrong_thread;
        foreign=foreign&&!session->published_particle_scene_scalar(failure)&&failure.kind==RetailGameSessionError::wrong_thread;
        foreign=foreign&&!session->store_current_scene_scalar_from_source({9},failure)&&failure.kind==RetailGameSessionError::wrong_thread;
        foreign=foreign&&!session->publish_particle_scene_scalar_from_210570(failure)&&failure.kind==RetailGameSessionError::wrong_thread;
        StartupFailure mf;
        foreign=foreign&&!main_binding::service_retail_frame_input(main,mf)&&mf.kind==StartupError::game_session&&
            mf.operation&&std::string_view(mf.operation)=="Main210570 owner thread/lifetime";
    });
    worker.join();
    check(foreign&&current(*session)==0x40000000u&&published(*session)==0x40000000u,
          "foreign-thread observers and writers refuse before publication");
    check(session->store_current_scene_scalar_from_source({0x40400000u},sf),"current scalar changes before missing Session control");
    startup.game_session.reset();
    check(!main_binding::service_retail_frame_input(main,f)&&f.kind==StartupError::game_session&&
          published(*session)==0x40000000u,"Main requires its actual Session before scalar store");
    startup.game_session=session;
    main.lifetime->retire();
    check(!main_binding::service_retail_frame_input(main,f)&&f.kind==StartupError::game_session&&
          published(*session)==0x40000000u,"retired Main refuses before scalar store");
    NativeRetailMainState replacement(startup,samples);
    check(current(*session)==0x40400000u&&published(*session)==0x40000000u,
          "Main recreation preserves separate current and last-published Session values");
    check(main_binding::service_retail_frame_input(replacement,f)&&published(*session)==0x40400000u,
          "replacement Main publishes through the same retained Session");
    check(!main.input_roles&&!main.participants&&!main.task_scheduler,
          "scalar publication requires no input-role participant or frontend scheduler provider");
    std::cout<<"PASS_NATIVE_RETAIL_PARTICLE_SCALAR "<<checks<<" checks; "<<reference.size()<<" retained-AOT constructed rows; source scene producers and full game open\n";
    return 0;
} catch(const std::exception& e) {std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}
