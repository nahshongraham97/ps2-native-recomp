# Bounded Armory compiler attempt

This is a private source-recovery experiment. No native admission, ownership,
transformed credit or game-acceptance claim is made. The canonical source and
build were not changed. No oracle or model was run. All task-created data is on D:.

## Full uploader

The hash-pinned SLUS_214.10 ELF is
`a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f`.
The actual PT_LOAD is offset0x100, VMA0x100000, file-backed size5561984.
The complete function range is [0x001D2670,0x001D2B40), 1232 bytes/308 words,
file offset862064. SHA256:
`d9a8a00fbfcb7970bbf15762f164252a6304f27cbbe6e8b13bb8d595d6885ca4`.
Every saved Ghidra instruction and its contiguous address rejoined the ELF,
including final JR RA and its delay slot. Main GP0x6540F0 is independently read
from the ELF .reginfo section; exact section offset/hash are in the receipt.

One careful authored draft was compiled with MW3.0.1b198-051011,
3.0.1b205-051227 and3.0.1b210-060308, each at-O3 and-O4 with
`-sdatathreshold 8`. The declaration places its two float arguments in the
float argument stream while Light/inverse pointers use a0/a1; emitted loads
and F12/F13 uses are consistent with the observed original ABI. That does
not recover the original source declarations or admit native pointer widths.

All six compilations succeeded. The unchanged strict checker accepted the
complete object-function extent and original-address relocations, then found:

| Configuration (all three builds) | Emitted bytes | Differing aligned words | Result |
| --- | ---: | ---: | --- |
| -O3 | 1208 | 303 | MISMATCH |
| -O4 | 1204 | 295 | MISMATCH |

The comparison is untrimmed and includes length differences. Word differences
are byte-difference accounting, not a semantic score. Exact matches are0/6;
union across toolchains and each single configuration are zero. No compiler
identity can be inferred. This bounded task stopped after one draft; it does
not constitute iterative refinement or proof that matching is impossible.

## Interior normal-scale block

Ghidra identifies 0x00318588 as inside the complete0x003182B0..0x0031882F
function (1408 bytes). The requested instruction starts0x00318588 through
0x0031860C inclusive occupy [0x00318588,0x00318610), 136 bytes/34 words,
file offset2197128. SHA256:
`7c751499e291acbbae9c013bae679fb6694ba6554edc78e8adb912204875ba00`.
All352 words of the containing function and the selected34 words rejoin the
same ELF. There is no standalone function extent here, so whole-function
matching is NOT APPLICABLE and was never attempted on a fabricated boundary.

The constructed scalar probe receives the already inverted AT row and the
matrix low flags. The original block includes the frame/matrix-invert calls;
those calls and its stack/control-flow context are outside the probe. Low
flags3 yield (1,1). Otherwise the block accumulates y*y then x*x then z*z,
takes SQRT, stores length and stores length itself when <=0, or1/length when
positive. In particular the source nonpositive branch does not invent a new
zero result. The authored C deliberately makes no exceptional EE-floating
point or accumulator-rounding claim; compiler scheduling may differ.

All six compiler configurations compiled this constructed scalar probe
(116 emitted bytes each). No original-body byte comparison applies. An
independent host compile at-O2, no fast math and FP contraction disabled,
executed three finite exact vectors: (3,4,0)->(5,.2), zero->(0,0), flags3
with(9,12,0)->(1,1). All three passed. This is a constructed native scalar
component check, not original EE execution or whole-function equivalence.

## Retained failures, provenance and limits

`matrix-01/FAILURE.json` preserves a driver assertion before any compilation:
the first draft sought GP in program headers instead of this ELF's .reginfo
section. The corrected run uses a fresh matrix-02 directory. The failed
driver source remains `run_matrix.failed-gp.py`.

`WRAPPER_FAILURE.json` preserves the final enclosing-shell exit failure:
after all twelve compiler cells and the host probe completed, the shell's
exit-status variable arrived empty. Child receipt completion and a separate
receipt validation establish the actual measured results; the wrapper is
still recorded as a failed command. No compiler cell was rerun to hide it.

The receipt pins parent owner-decision A1-A8, the parent AGENTS matching-source
pilot paragraph separately from changing resume prose, the execution
contract, original listings, checker, draft, compiler and wrapper identities.
Process checks before each pair of compiler jobs found no Windows/WSL oracle.
Jobs ran sequentially on one CPU core; no shared tool configuration changed.

Publish only authored Python controllers, prose and JSON receipts/manifest.
All C compiler drafts/probes remain PRIVATE, along with objects, compiler
executables, original word/listing copies, disassembly and the host probe
executable. The driver requires the private listings identified
in its receipt plus the pinned ELF/toolchain; those inputs are not bundled.
The first failure and shell failure are integral to the result. Original
types, native64bit ABI/data ownership, exceptional arithmetic, callees,
production binding, same-scenario oracle parity and full-game acceptance
remain OPEN. Ledger20/2/236 is unchanged.
