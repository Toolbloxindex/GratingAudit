# Verify GratingAudit

## No accounts, data or network

Open [GratingAudit.html](GratingAudit.html) directly. Row 11 starts at 440 nm. Switch the motion rule to see which placements fail. Under Optical cost, inspect either simulated repair, check all four tolerances, choose a wavelength or jump back to the exact layout. Under Repairs, change the target row, compare the two resolutions and switch between repeated and additional wavelengths. [How to interpret these results](optical/notes/REPAIR.md). The [clearance calculator](optical/demo/Clearance.html) also accepts compatible files locally. The [orientation viewer](optical/demo/Grating.html) explores a different example.

For the saved field and placement results use Python 3.12 from the repository root. Omit the second command if Node.js is unavailable. The Node tests require no package installation.

~~~sh
python -B -S verify.py
python -B -S verify.py --node
~~~

The first command verifies the two frozen plans, archived optical file digests, energy and channel counts, independent consistency of the optical comparisons, the numerical geometry summaries and the exact offline HTML build. This is a replay of calculations from archived evidence. It does not rerun Maxwell solvers or rederive the geometry from the original masks. The second runs JavaScript checks, including all 1,800 placements, eight invalid choices, three spectral comparisons, 176 plots of the two repair strategies and nine altered exports. Both require unmodified input bytes. Keep assertions enabled.

## Check the proofs against all 42 inputs

The immutable [input manifest](continuous/source.csv) names every public source file and its byte digest. The following first command downloads only missing files to the local cache and verifies the pinned list. The second can run offline. The original source masks are excluded from this package.

~~~sh
python -B -S continuous/fetch.py --raw cache/raw
python -B -S verify.py --raw cache/raw --node
~~~

The [continuous proofs](continuous/README.md) include 72 bounds on the 36 binary layouts plus 12 on separately thresholded examples. The six thresholded layouts play no part in the main decision. The independent [pitch check](continuous/PITCH_CHECK.md) tests all 1,440 heights and motion settings including negative cases. The viewer adds the supplied state as a fifth option. Its distance checker uses the original unsimplified masks. The SVGs are simplified display contours. The exported JSON includes a physical distance and placement that can be checked directly.

~~~sh
python -B -S viewer/check_export.py GA-row11-pitch440.json --raw cache/raw
~~~

## Repeat geometric searches and optical selection

Use a fresh Python 3.12 virtual environment. The recorded interpreter was 3.12.14. These packages were used for the numerical search and viewer drawing. Install only where needed.

~~~sh
python -m pip install numpy==2.5.5 scipy==1.18.1 psutil==7.2.2 requests==2.34.2 opencv-python-headless==5.1.0.95
python -B pitch/test_solver.py
python -B pitch/sweep.py --cache cache/raw --check
python -B power/selection.py --check --fetch
python -B viewer/prepare.py --check
~~~

The third Python script checks the seven choices using the saved complex amplitudes. Its fetch switch retrieves the public leaderboard index, material table and three numbered masks if missing, with pinned digests. Omit the switch offline once these inputs are in the cache. First run the complete raw preparation above.

## Rerun the fields

The simulation calls are CPU-only. Use an empty, new output directory. With the verified cache present the preparation command copies only the source modules, cached numerical inputs and reference measurement needed for independent repetition. It does not reuse the recorded choices, repair spectra or summary. Do not copy upstream Python into the replay tree.

~~~sh
python -B -S verify.py --prepare ../field-replay
cd ../field-replay
python -m pip install torch==2.10.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install spectra-rcwa==1.7.4 jax==0.12.1 fmmax==1.7.1
python -B power/selection.py
python -B power/run.py --through validate
python -B power/run.py --through endpoints
python -B power/run.py
python -B -S power/score.py
python -B -S power/score.py --check
~~~

Use the same interpreter as the geometry search or install its dependencies in the new environment as well. FMMAX 1.7.1 reported a leading v. SPECTRA uses the CPU PyTorch wheel here. No GPU runtime is needed. The solver completes one receipt at a time and rechecks the case specification before reuse. Rerun the same stage after an interruption. If a changed environment alters a numerical gate, retain its result separately. Floating-point details and timings may differ. Compare the selected masks, motions and decisions, including per-color differences in [power/score.json](power/score.json). Regenerating a timing file will naturally give it a different digest.

For the earlier studies, imports and credits see [optical/README.md](optical/README.md), [optical/notes/SOURCES.md](optical/notes/SOURCES.md) and [the new simulation report](power/README.md). Run optical subproject commands from that folder when requested. Historical plans, failed controls and logged changes are retained. The stages are separate studies. They cannot be treated as independent measurements of one device.

## Interpretation

This is a numerical research tool for discussing design tradeoffs. A geometry proof applies to the specified closed squares, order, margins, orientations and periods. A change in one downstream process assumption changes the question. No correction to the upstream benchmark, actual fabrication, yield guarantee or continuous-spectrum certificate is claimed.
