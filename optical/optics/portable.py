"""Generate a small self-contained CLI and optional human-run calibration notebook."""
from pathlib import Path
import json
from optics.data import library,REPORT,SOURCE,substrate,eps_tio2
def make():
    lib,source=library(24)
    read=lambda f:json.loads((REPORT/f).read_text())
    reference=dict(url=SOURCE+source['rec']['path'],blob=source['sha'],mask=source['mask_sha256'],
                   height=source['thickness'],silica=substrate(.65),epsilon=eps_tio2(.65))
    trace=[json.loads(line) for line in (REPORT/'O1_trace.jsonl').read_text().splitlines()]
    for rad in (3,5,7):
        states=[]
        for q in (0,1):
            if rad==3:r=read(f'benchmark_24_0_{q}_0_normal_cpu_f64_1_circular_3.json')
            else:r=read(f'O1_{rad}_f32_1_{q}.json')
            power={k:r[k][2] for k in ('absolute','relative')}
            power['terms']=r['terms']
            if rad==7:
                t=[s['cpu'] for s in trace if s['rad']==7 and s['swapped']==q]
                power['cpu_red']=t[-1]-t[-2]
            states.append(power)
        reference[str(rad)]=states
    output=Path('demo');output.mkdir(exist_ok=True)
    src=Path('portable/calibration.template').read_text(encoding='utf8').replace('@@RECORD@@',repr(reference))
    compile(src,'calibrate.py','exec')
    (output/'calibrate.py').write_text(src,encoding='utf8',newline='\n')
    cells=[]
    def add(kind,source):
        d=dict(cell_type=kind,id='measure-'+str(len(cells)),metadata={},source=source.strip().splitlines(keepends=True))
        if kind=='code':
            d.update(outputs=[],execution_count=None);compile(source,'cell','exec')
        cells.append(d)
    add('markdown',"""# Grating verification and timing

This notebook is optional. The standalone exhibit opens offline without a Colab session. The notebook starts in inspection mode. It never uploads designs, mounts a drive or starts a full sweep. It reads one public 282 kB source file only after you enable that option.

**Before connecting a paid accelerator** check your remaining units, their expiry and the current CU/hour quote on the selected runtime. A connected runtime can incur charges before and after the Python timer. Run only with explicit authorization. Stop and disconnect immediately after the probe. No price or availability is assumed.

**Antes de conectar una GPU** comprueba el saldo, la caducidad y la tarifa actual en CU por hora. La sesión puede consumir saldo antes y después de ejecutar Python. El modo inicial solo muestra indicaciones. Para comprobar los resultados sin usar Colab, abre el archivo HTML local.

The geometry is by Martin F. Schubert, [source layout](URL), [MIT license](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/LICENSE). [SPECTRA-RCWA](https://pypi.org/project/spectra-rcwa/1.7.4/) is the independently developed MIT solver. This notebook is a separate implementation of a measurement protocol.""".replace('(URL)','('+reference['url']+')'))
    add('code',src.split('def cli():')[0]+'\nprobe()\n')
    add('markdown',"""## Optional solver setup

The Python environment needs NumPy and PyTorch. The complex64 CUDA branch additionally needs PyTorch 2.8 or later with NVRTC kernel support. This cell can install the pinned 123 kB solver wheel without changing PyTorch. Leave it disabled when the package is already available.""")
    add('code',"""install_solver = False
if install_solver:
    import subprocess, sys
    req = Path('grating-requirements.txt')
    req.write_text(WHEEL+'\\n', encoding='utf8')
    subprocess.run([sys.executable,'-m','pip','install','--only-binary=:all:','--no-deps','--require-hashes','-r',str(req)],check=True)
""")
    add('markdown',"""## Optional CPU smoke test

This runs the two actual masks at 650 nm with 211 modes and checks the numerical values against saved CPU references. It does not validate the full spectral sweep. The public file is fetched into memory and checked against both its pinned source identity and binary mask digest.""")
    add('code',"""run_cpu = False
if run_cpu:
    cpu = probe(mode='cpu', public_layout=True, receipt='optics-cpu.json')
""")
    add('markdown',"""## Optional GPU calibration only

Enter the live positive CU/hour rate and a cap of at most 5 existing units. Set authorized=True only for an explicitly authorized test. The timer is a soft stop of at most ten minutes, also limited by the quote and cap. It cannot interrupt an in-flight solve or account for prior setup or idle session costs.

The test covers two nonidentical masks at 211, 615 and 1,207 modes. It checks flux conservation, per-channel error ≤0.001, device memory and synchronized warm wall times. It reports the ratio to a single local CPU thread on the same red solve. A ratio below five fails the speed gate. This is a timing comparison on one color. It does not establish a general GPU speedup or a budget for a full campaign.""")
    add('code',"""authorized = False
live_cu_per_hour = None
cap_in_existing_units = None
if authorized:
    receipt = probe(mode='cuda', public_layout=True, authorized=authorized,
                    cu_hour=live_cu_per_hour, cu_cap=cap_in_existing_units,
                    seconds=300, receipt='optics-gpu.json')
else:
    print('GPU probe is off. No rate was assumed.')
""")
    add('markdown',"""## After the run

Keep the small JSON receipt if needed. Disconnect and delete the runtime even when a check fails. The script cannot stop notebook billing. All larger work requires its own scientific and resource decision.

Guarda el recibo JSON si hace falta. Desconecta y elimina el entorno de ejecución aunque falle una comprobación.""")
    notebook=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(name='python3',language='python',display_name='Python 3')),cells=cells)
    (output/'Calibration.ipynb').write_text(json.dumps(notebook,indent=1,ensure_ascii=False),encoding='utf8',newline='\n')
    print(len(src),len(cells),len(json.dumps(notebook)))
if __name__=='__main__':make()
