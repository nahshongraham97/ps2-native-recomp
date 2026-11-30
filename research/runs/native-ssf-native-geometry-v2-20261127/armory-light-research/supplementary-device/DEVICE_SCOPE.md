# Supplementary native display device identity

The private probe calls exactly `NativeOffscreenDisplayService::create(64,48)`
then `acquire_context`, with the default factory arguments and no GPU-selection
flags or overrides. It reports:

- GL_VENDOR: `ATI Technologies Inc.`
- GL_RENDERER: `AMD Radeon RX 6800 XT`
- GL_VERSION: `4.6.0 Compatibility Profile Context 26.11.2.261112`
- Actual pixel format14; `PFD_GENERIC_FORMAT=0`.
- The loaded module supplying `glCreateShader` is the AMD `atio6axx.dll` in
  the Windows DriverStore, SHA256
  `6387756f433f856a7ae07a4138ae54854de86bbf77f722f96f618bf15da19fb3`.

GL error was0, the64x48 context was current, and `release_context` succeeded.
No software-renderer name was detected. These are driver-advertised device
identity and pixel-format evidence, not a measurement of GPU work. This was a
supplementary separate context from the same native factory, not the exact
canonical fixture context and not whole-game acceptance.

Compilation and linking used the existing geometry target's actual Ninja
recipe and compiler; only the private source/object/executable/import-library
outputs were substituted. All37 explicit read-only link libraries, the display
implementation/header, fixture source and display factory object remained
hash-identical before and after linking. Jobs inherited a single CPU affinity.
The linker's otherwise-relative import-library output was redirected to D:.
No canonical compile, link, source write, driver/settings change, oracle or
model request was performed. Relevant graphics environment overrides were
absent in the inherited process environment.

`RESULT.json` pins source, controller, compiler/linker, queried recipe,
arguments, source/library/object/binary, output and loaded driver module.
Private executable/object/import-library and toolchain binaries are not
publication artifacts. The authored probe/controller and JSON/text evidence
can be reviewed independently from those private binaries. Native credit0.
