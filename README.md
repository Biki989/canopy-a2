# Canopy A2 · autonomous simulation lab

[**Launch the live flight lab**](https://biki989.github.io/canopy-a2/) · [Explore the 3D assembly](https://biki989.github.io/canopy-a2/assembly.html) · [Flight report and circuits](https://biki989.github.io/canopy-a2/A2-Flight-Report.pdf)

A virtual greenhouse drone maps its surroundings, detects plants, visits inspection stations and returns home. Six scenarios cover the full survey, a new obstacle, crosswind, low charge, lidar loss and camera failure.

![Canopy A2 in the greenhouse simulator](design/ui-wide.png)

## Try a flight online

1. Select a scenario and press **Play** to watch the recorded simulation. Press **New trial** to run a fresh random seed in a browser worker. The first run downloads Pyodide 0.28.3, NumPy and OpenCV from jsDelivr. No server processes flight data. A new recording stays in the current tab until you reload.
2. Switch between Follow, Wide and Top. Drag to orbit, scroll to zoom, or jump to an observation using the plant buttons. The camera panel shows the detector’s synthetic input separately from the illustrative 3D view.
3. Ask the read-only assistant about battery, position, samples, mapping, results or why a flight ended. It uses a local intent classifier and telemetry. It has no flight controls.

The final desktop campaign met the expected outcomes in 168 simulated runs. There were 84 complete surveys, 56 early returns and 28 local landings. See the [report](A2-Flight-Report.pdf) for the underlying assumptions and earlier failures. No physical aircraft was flown.

## Offline and desktop use

Open **Mission.html** for offline replays or **Explore.html** for the 3D assembly in a WebGL 2 browser. Both files embed the 3D model. To run new trials locally, install the Python dependencies below and start the lab from the repository root. It listens on the loopback interface, normally at http://127.0.0.1:8741/. Stop it with Ctrl+C.

```sh
python -m pip install numpy opencv-python torch pillow
python lab.py
```

The desktop tests used Python 3.12 with NumPy, OpenCV, PyTorch 2.5.1 and Pillow. CPU inference works without a CUDA installation. A fresh Python environment needs those packages. CUDA was used for training. These commands run from A2.

```sh
python sim/check.py
python sim/mission.py --case survey --seed 200 --record --output runs/my-test
python sim/mission.py --repeat 12 --seed 100 --output runs/my-batch
python sim/assistant.py camera "Why did it return?"
python sim/assistant.py survey "What is the position?" 15
python bench/check.py
```

Supply a time in seconds to ask about a prior frame. The Python assistant reads the six original mission logs. The browser also reads fresh trials. Use a unique output folder for experiments. The default run writes results.json in runs and the record option also replaces the selected scenario logs.

## What the simulator does

- A conventional autopilot mixes four lagged motor forces for a six-degree-of-freedom rigid body. Motor parameters, inertia, 0.86 kg mass, 4S energy model and drag are assumptions. The fast attitude loop abstracts an ideal IMU. It runs at 100 Hz. The outer loop runs at 10 Hz.
- The perimeter, initial pose, launch pad and three inspection coordinates are given. Interior posts are discovered by noisy horizontal range scans. A planar extended Kalman filter estimates position, heading and initially unknown reflector positions using relative motion and unlabelled reflector observations. These are simplified synthetic measurements. A persistent endpoint grid conservatively retains obstacles. A* replans with inflated obstacles. A learned table limits approach speed and a geometric braking layer can further reduce it.
- A CNN detects green planters and orange posts at 5 Hz. The planner relies on ranging for clearance. The mission waits for four centred plant confirmations over eight frames including the latest frame. Temperature and humidity in the replay are generated. Hovering can disturb leaves and humidity. This revision performs fly-by inspections and lands at home. The A1 stationary observation and two-image comparison utilities are retained under bench.
- The battery test overrides the simulated gauge at 14.3 s. A low reading prompts an early return. Loss of camera confirmation prompts a return without logging a false observation. Missing lidar triggers braking followed by a local landing over a floor assumed safe. The scenario named detour introduces an extra stationary post at 3.1 s.
- True position drives the environment, scoring and rendering. The navigation layer receives noisy flow, gyro, height, climb, range, reflector and image data. Guidance operates on the estimate. The replay shows estimated XY error against true XY. Visual propeller rotation is illustrative.
- The final regression batch used seeds 42–57 and separate evaluation seeds 100–111 across all six scenarios. See runs/results.json and runs/holdout/results.json. Early development failures are preserved in runs/initial.json and runs/iteration.json. Later button tests are separate from the 168-run batch. The batch does not establish field safety.
- Full-survey success requires three observations, the expected outcome, horizontal clearance above 7 cm outside a conservative 0.218 m radial envelope, contact speed below 0.65 m/s and return within 0.25 m. Fault cases require their specific fault and response. A local lidar-loss landing has no home-distance test. The simulation stops on geometric collision, excessive altitude or timeout. It excludes people, changing floor height, occluded overhead hazards and realistic optical and radio failures.

## Development files

- sim/vision.py contains the synthetic renderer, CNN and scoring rules. Running it evaluates and updates detector.json. The --train option replaces the model. The --camera 0 option opens an optional local, display-only camera preview. Synthetic weights have no verified real-world accuracy.
- sim/policy.py trains and writes the four-action Q-table. The table is a speed governor. Navigation and attitude control use explicit algorithms.
- sim/assistant.py with no parameters rebuilds intent.json. The assistant uses TF-IDF similarity and fixed response templates. It has no external service dependency.
- electronics/ includes the revised harness, candidate BOM, retained Sense A1 board and new Link A2 board. Run check.py with Shapely 2 and verify.py with kiutils 1.4.8 in that directory to repeat geometry and pin checks. link.py overwrites the two Link A2 design files. Footprints and symbols are embedded. Native KiCad loading, ERC, DRC and fabrication remain pending.
- rtl/ retains the A1 Verilog green-pixel filter and its formal equivalence test. The CNN runs in software. No new chip or FPGA implementation is claimed.
- model/ includes the Blender 5.3 scene, mesh export and render. From a fresh Blender background process use `blender -b --factory-startup -P model/build.py -- --final` to regenerate them. The source script assumes Windows Arial Bold. It clears that process's scene and replaces the generated assets.
- design/ contains the pages, assembly viewer, browser scripts and report source. To rebuild the HTML, install three@0.180.0 and esbuild@0.25.10 under work via npm and run `node design/bundle.cjs`. The PDF uses ReportLab, Pillow and Windows fonts. It records the original test campaign and includes captured screenshots.
- Geometry and lighting are procedural. No external drone assets were imported. The viewer includes Three.js under its MIT license in design/THREE-LICENSE.txt. Official component documents are linked on the last report page.

## GitHub Pages build

The web build serves index.html and assembly.html directly, sharing the GLB and mission records. The browser runs the same physics, guidance, map and mission modules used on desktop. The web detector runs the same CNN weights with batch normalisation folded into the convolutions. Run `python web/export.py` to regenerate its weights and check raw outputs against PyTorch on 320 held-out frames.

After editing the web sources, install `npm install --prefix work three@0.180.0 esbuild@0.25.10`, then run `node design/bundle.cjs` and `node design/deploy.cjs` to refresh the offline and hosted files. Publish from the root of main. Use an HTTP server to preview index.html locally.

## Physical boundary

Nothing here arms hardware. No real autopilot firmware, hardware-in-the-loop test, powered circuit, physical flight or measured payload performance is included. The Link A2 board ships as a design with both serial links specified unpopulated. The two systems still share a ground. There is no galvanic isolation. Current protection, cable selection, connector pin mapping, ESC interface, power sequencing and thermal design need independent review. The virtual prototype assumes an unobstructed landing area. Never rely on that assumption for a real aircraft. Use the 3D model only for inspection. Its shells are solid, internal clearances are provisional and the blades are decorative.

