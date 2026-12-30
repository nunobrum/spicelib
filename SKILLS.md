# spicelib Skills and Workflows

This guide summarizes the capabilities available in this repository and points to the modules and workflows that implement them. `spicelib` is a Python toolkit for working with SPICE simulation inputs and results, especially for LTspice, Ngspice, QSPICE, and Xyce.

## Capability map

| Skill | Main modules | What it helps with |
|---|---|---|
| Reading and writing waveform data | `spicelib.raw` | Read simulator `.raw`/`.qraw` results, access traces and plots, interpolate trace values, and write compatible RAW files. |
| Editing circuit inputs | `spicelib.editor` | Read and update SPICE netlists, LTspice `.asc` schematics, and QSPICE `.qsch` schematics without manual GUI editing. |
| Running simulations | `spicelib.sim`, `spicelib.simulators` | Launch simulator runs, manage output and callbacks, and execute multiple simulations in parallel. |
| Sweeps and batch variations | `spicelib.sim.sim_stepping` | Run parameter and component-value variations, including multi-dimensional sweeps. |
| Tolerance and sensitivity studies | `spicelib.sim.tookit` | Perform Monte Carlo, worst-case, fast worst-case, and quick sensitivity analysis. |
| Logs and simulator outputs | `spicelib.log` | Parse simulator log and operating-point data. |
| Command-line workflows | `spicelib.scripts` | Convert raw files, plot results, process LTspice step output, build histograms, run a simulation server, and convert ASC schematics to QSCH. |
| Distributed simulation | `spicelib.client_server` | Coordinate simulation work across a server and clients. |

## Common workflows

### Inspect simulation results

Use `RawRead` to load a result file, select a trace by name, and access its data:

```python
from spicelib import RawRead

raw = RawRead("simulation.raw")
time = raw.get_trace("time").get_wave()
output = raw.get_trace("V(out)").get_wave()
```

`RawRead` also supports multiple plots and stepped results. Use the trace and axis APIs in `spicelib.raw` when you need to select a step, retrieve individual points, or interpolate values at a requested axis position.

### Change a netlist and run it

`SpiceEditor` can update component values, parameters, models, and simulation directives. `SimRunner` submits the edited circuit to a simulator integration:

```python
from spicelib import SimRunner, SpiceEditor
from spicelib.simulators.ltspice_simulator import LTspice

circuit = SpiceEditor("circuit.net")
circuit.set_component_value("R1", "10k")
circuit.set_parameters(TEMP=25)

runner = SimRunner(simulator=LTspice, output_folder="sim_output")
runner.run(circuit)
```

The simulator executable and simulator-specific options depend on the local installation. See `spicelib.simulators` and the README sections on simulator paths and runner behavior.

### Edit schematic files

Use `AscEditor` for LTspice `.asc` files and `QschEditor` for QSPICE `.qsch` files. Both build on the editor abstractions in `spicelib.editor`; consult their methods and examples before directly editing serialized file contents.

### Run parameter sweeps and analyses

Use `SimStepper` with an editor and a runner for repeated simulation variations. For tolerance studies, start with the relevant analysis class in `spicelib.sim.tookit`, such as `Montecarlo`, `WorstCaseAnalysis`, `FastWorstCaseAnalysis`, or `QuickSensitivityAnalysis`. These workflows typically produce multiple simulation outputs that can then be inspected with `RawRead`.

### Use command-line tools

The installed entry points are declared in `pyproject.toml`:

- `ltsteps` — extract and format stepped LTspice results.
- `histogram` — calculate and plot distributions from simulation data.
- `rawplot` — plot data from RAW files.
- `raw_convert` — convert between supported raw-file representations.
- `run_server` — start the simulation server.
- `asc_to_qsch` — convert LTspice ASC schematics to QSPICE QSCH.

Run each command with `--help` to see its supported arguments.

## Development entry points

- Package code is under `spicelib/`; public convenience imports are exposed by `spicelib/__init__.py`.
- Tests are `unittest` modules under `unittests/`, with example circuit and result files under `examples/`.
- Run a targeted test module with `python unittests/test_rawreaders.py`, or follow `.github/workflows/unittest.yml` for the CI test commands.
- Python 3.10 or newer is required. Project dependencies and CLI entry points are maintained in `pyproject.toml`.
- See `AGENTS.md` for repository layout, coding conventions, contribution guidance, and test details. The README contains fuller API and usage documentation.
