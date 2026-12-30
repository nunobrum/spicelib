#!/usr/bin/env python

# -------------------------------------------------------------------------------
#
#  ███████╗██████╗ ██╗ ██████╗███████╗██╗     ██╗██████╗
#  ██╔════╝██╔══██╗██║██╔════╝██╔════╝██║     ██║██╔══██╗
#  ███████╗██████╔╝██║██║     █████╗  ██║     ██║██████╔╝
#  ╚════██║██╔═══╝ ██║██║     ██╔══╝  ██║     ██║██╔══██╗
#  ███████║██║     ██║╚██████╗███████╗███████╗██║██████╔╝
#  ╚══════╝╚═╝     ╚═╝ ╚═════╝╚══════╝╚══════╝╚═╝╚═════╝
#
# Name:        sweep_iterators_unitest.py
# Purpose:     Tool used validate the sweep_iterators.py module
#
# Author:      Nuno Brum (nuno.brum@gmail.com)
#
# License:     refer to the LICENSE file
# -------------------------------------------------------------------------------

# Python Libs
import sys        # python path handling
import os         # platform independent paths
import unittest   # performs test
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
#
# Module libs
sys.path.append(os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../"))   # add project root to lib search path
from spicelib.utils.sweep_iterators import sweep, sweep_n, sweep_log, sweep_log_n  # Python Script under test
from spicelib import SpiceEditor
from spicelib.sim.sim_stepping import SimStepper
#------------------------------------------------------------------------------


class test_sweep_iterators(unittest.TestCase):


    def test_iterator_objects(self):
        """
        @note  iterator_objects
        """
        # *****************************
        # check
        self.assertListEqual(list(sweep(10)), [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        self.assertListEqual(list(sweep(1, 8)), [1, 2, 3, 4, 5, 6, 7, 8])
        self.assertListEqual(list(sweep(2, 8, 2)), [2, 4, 6, 8])
        self.assertListEqual(list(sweep(2, 8, -2)), [8, 6, 4, 2])
        self.assertListEqual(list(sweep(8, 2, 2)), [8, 6, 4, 2])
        self.assertListEqual(list(sweep(0.3, 1.1, 0.2)), [0.3, 0.5, 0.7, 0.9000000000000001, 1.1])
        self.assertListEqual(list(sweep(15, -15, 2.5)),
                             [15.0, 12.5, 10.0, 7.5, 5.0, 2.5, 0.0, -2.5, -5.0, -7.5, -10.0, -12.5, -15.0])
        self.assertListEqual(list(sweep(-2, 2, 2)), [-2, 0, 2])
        self.assertListEqual(list(sweep(-2, 2, -2)), [2, 0, -2])
        self.assertListEqual(list(sweep(2, -2, 2)), [2, 0, -2])
        self.assertListEqual(list(sweep(2, -2, -2)), [2, 0, -2])
        self.assertListEqual(list(sweep_n(0.3, 1.1, 5)), [0.3, 0.5, 0.7, 0.9000000000000001, 1.1])
        self.assertListEqual(list(sweep_n(15, -15, 13)),
                             [15.0, 12.5, 10.0, 7.5, 5.0, 2.5, 0.0, -2.5, -5.0, -7.5, -10.0, -12.5, -15.0])
        self.assertListEqual(list(sweep_log(0.1, 11e3, 10)), [0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0])
        self.assertListEqual(list(sweep_log(1000, 1, 2)),
                             [1000, 500.0, 250.0, 125.0, 62.5, 31.25, 15.625, 7.8125, 3.90625, 1.953125])
        for a, b in zip(list(sweep_log_n(1, 10, 6)),
                             [1.0, 1.584893192461113, 2.5118864315095806, 3.981071705534973, 6.309573444801934,
                              10.0]):

            self.assertAlmostEqual(a, b)
        for a, b in zip(list(sweep_log_n(10, 1, 5)),
                             [10.0, 5.623413251903491, 3.1622776601683795, 1.7782794100389228, 1]):
            self.assertAlmostEqual(a, b)


    def test_sweep_n_count_and_endpoint(self):
        for start, stop, count in ((0.1, 0.3, 4), (0.3, 0.1, 4),
                                   (0, 0.3, 38), (1, 0.1, 4),
                                   (-0.1, -1, 4)):
            with self.subTest(start=start, stop=stop, count=count):
                iterator = sweep_n(start, stop, count)
                points = list(iterator)
                self.assertEqual(len(points), count)
                self.assertAlmostEqual(points[0], start)
                self.assertAlmostEqual(points[-1], stop)
                for i, point in enumerate(points):
                    self.assertAlmostEqual(point, start + i * (stop - start) / (count - 1))
                # A sweep can be reused as a dimension in a multidimensional sweep.
                self.assertEqual(list(iterator), points)


    def test_sweep_n_requires_at_least_two_integer_points(self):
        for count in (0, 1, -2):
            with self.subTest(count=count), self.assertRaises(ValueError):
                sweep_n(0.1, 0.3, count)
        with self.assertRaises(TypeError):
            sweep_n(0.1, 0.3, 3.5)
        self.assertEqual(list(sweep_n(0.1, 0.3, 2)), [0.1, 0.3])
        for start, stop in ((float("nan"), 1), (0, float("inf")), (-float("inf"), 1)):
            with self.subTest(start=start, stop=stop), self.assertRaises(ValueError):
                sweep_n(start, stop, 4)

    def test_sweep_n_preserves_all_multidimensional_simulation_points(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "divider.cir"
            path.write_text("* test divider\nV1 in 0 0.1\nR1 in 0 1k\n.param temp_control=25\n.end\n", encoding="ascii")
            editor = SpiceEditor(path)
            observed = []
            runner = Mock()

            def capture(edited_netlist, **kwargs):
                observed.append((float(edited_netlist.get_parameter("temp_control")),
                                 edited_netlist.get_component_floatvalue("V1")))
                return None

            runner.run.side_effect = capture
            stepper = SimStepper(editor, runner)
            stepper.add_param_sweep("temp_control", (25, 75))
            stepper.add_value_sweep("V1", sweep_n(0.1, 0.3, 4))
            stepper.run_all()

        self.assertEqual(len(observed), 8)
        self.assertEqual([temp for temp, _ in observed], [25] * 4 + [75] * 4)
        for i in (0, 4):
            self.assertAlmostEqual(observed[i][1], 0.1)
            self.assertAlmostEqual(observed[i + 3][1], 0.3)
        runner.wait_completion.assert_called_once()


#------------------------------------------------------------------------------
if __name__ == '__main__':
    unittest.main()
#------------------------------------------------------------------------------
