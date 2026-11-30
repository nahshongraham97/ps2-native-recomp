// Supplementary device identity from the fixture's exact native display factory.
// This is a separate context; it does not identify the canonical fixture's
// particular context or prove rendering, source equivalence or game acceptance.
#include "mka/retail_display_service.hpp"
#include <cstdio>
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <GL/gl.h>
int main() {
    using namespace mka::retail;
    DisplayServiceFailure failure;
    auto display=NativeOffscreenDisplayService::create(64,48,failure);
    if(!display){std::fprintf(stderr,"create: %s\n",failure.message);return 1;}
    if(!display->acquire_context(failure)){std::fprintf(stderr,"acquire: %s\n",failure.message);return 2;}
    const auto vendor=reinterpret_cast<const char*>(glGetString(GL_VENDOR));
    const auto renderer=reinterpret_cast<const char*>(glGetString(GL_RENDERER));
    const auto version=reinterpret_cast<const char*>(glGetString(GL_VERSION));
    const GLenum error=glGetError();
    std::printf("GL_VENDOR=%s\nGL_RENDERER=%s\nGL_VERSION=%s\n",vendor?vendor:"",renderer?renderer:"",version?version:"");
    std::printf("GL_ERROR=%u\nCONTEXT_CURRENT=%u\nTARGET_WIDTH=%u\nTARGET_HEIGHT=%u\n",error,
        display->is_context_current()?1U:0U,display->target_width(),display->target_height());
    // Supplement strings with the actual current pixel-format implementation
    // flags and loaded module supplying one standard GLSL entry point.
    HDC dc=wglGetCurrentDC();PIXELFORMATDESCRIPTOR pfd{};
    const int format=dc?GetPixelFormat(dc):0;
    const bool described=format&&DescribePixelFormat(dc,format,sizeof(pfd),&pfd);
    std::printf("PIXEL_FORMAT=%d\nPIXEL_FORMAT_DESCRIBED=%u\nPFD_GENERIC_FORMAT=%u\nPFD_GENERIC_ACCELERATED=%u\n",format,described?1U:0U,
        described&&(pfd.dwFlags&PFD_GENERIC_FORMAT)?1U:0U,described&&(pfd.dwFlags&PFD_GENERIC_ACCELERATED)?1U:0U);
    char module_path[32768]{};HMODULE module{};
    const auto entry=wglGetProcAddress("glCreateShader");
    if(entry&&GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
        reinterpret_cast<LPCSTR>(entry),&module))GetModuleFileNameA(module,module_path,sizeof(module_path));
    std::printf("GLSL_ENTRY_MODULE=%s\n",module_path);
    const bool valid=vendor&&renderer&&version&&error==GL_NO_ERROR&&display->is_context_current();
    if(!display->release_context(failure)){std::fprintf(stderr,"release: %s\n",failure.message);return 3;}
    std::printf("CONTEXT_RELEASED=%u\n",display->is_context_current()?0U:1U);
    display.reset();
    if(!valid)return 4;
    std::puts("SUPPLEMENTARY_NATIVE_DISPLAY_DEVICE_PROBE_PASS");
    return 0;
}
