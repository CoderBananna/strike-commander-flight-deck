from pathlib import Path
g=Path("Draw17")
cpu=g/'source/src/cpu'
s=(g/'original.cpp').read_bytes().decode('latin1')
s=s.replace('#include "sc17.inc"','#include "sc17.inc"\n#include "stage.inc"')
s=s.replace(' const bool sc_measure=', ' if(GCC_UNLIKELY(sc_ip==0x2b6c4 || (scope3::active && (sc_ip==0x2b6ea || sc_ip==scope3::after || sc_ip==scope3::done))))scope3::point(sc_ip);\n const bool sc_measure=')
(cpu/'core_dyn_x86.cpp').write_bytes(s.encode('latin1'))
(cpu/'sc17.inc').write_bytes((g/'sc17.inc').read_bytes())
(cpu/'stage.inc').write_bytes((g/'stage.inc').read_bytes())
