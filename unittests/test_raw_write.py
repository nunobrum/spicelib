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
# Name:        test_rawreaders.py
# Purpose:     Test the raw readers, in all dialects
#
# Author:      hb020
#
# License:     refer to the LICENSE file
# -------------------------------------------------------------------------------
"""
@author:        nunobrum
@copyright:     Copyright 2025

@license:       GPLv3
@maintainer:    Nuno Brum
@email:         nuno.brum@gmail.com

@file:          test_raw_write.py
@date:          2025-02-12

@note           spicelib raw_read unit test, on all supported simulators
                  run ./test/unittests/test_rawreaders
"""
import os  # platform independent paths
# ------------------------------------------------------------------------------
# Python Libs
import sys  # python path handling
import tempfile
import unittest  # performs test
import logging

sys.path.append(
    os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../"))  # add project root to lib search path

from spicelib.raw.raw_classes import TraceRead, Axis
from spicelib import RawWrite, Trace
from spicelib import RawRead
import numpy as np


testfiles_dir = '../examples/testfiles/' if os.path.abspath(os.curdir).endswith('unittests') else './examples/testfiles/'
golden_dir = './golden/' if os.path.abspath(os.curdir).endswith('unittests') else './unittests/golden/'
temp_dir = './temp/' if os.path.abspath(os.curdir).endswith('unittests') else './unittests/temp/'


def has_ltspice_detect():
    from spicelib.simulators.ltspice_simulator import LTspice
    global ltspice_simulator
    ltspice_simulator = LTspice
    # return False
    return ltspice_simulator.is_available()


# ------------------------------------------------------------------------------
has_ltspice = has_ltspice_detect()
skip_ltspice_tests = not has_ltspice
print("skip_ltspice_tests", skip_ltspice_tests)
hide_exe_print_statements = True  # set to False if you want Spice to log to console
# ------------------------------------------------------------------------------

def axis_are_equal(trace1, trace2, max_diff=1e-12, max_diff_pct=0.01) -> bool:
    """
    @brief  Returns the maximum difference between two traces
    @param  trace1  TraceRead or Axis object
    @param  trace2  TraceRead or Axis object
    @return float   Maximum difference between the two traces
    """
    x = y = 0
    while x < len(trace1) and y < len(trace2):
        err = trace1[x] - trace2[y]
        if abs(err) < max_diff:
            x += 1
            y += 1
        elif trace1[x] < trace2[y]:
            x += 1
        else:
            y += 1
        if abs(x/len(trace1) - y/len(trace2)) > max_diff_pct:
            print(f"Axis are not equal: {x/len(trace1)*100}% vs {y/len(trace2)*100}%")
            return False
    return True


class TestRawWrite(unittest.TestCase):

    def test_descending_dc_sweep(self) -> None:
        raw = RawWrite()
        raw.add_trace(Trace("V1", [4., 2., 0.], numerical_type="double"))
        raw.add_trace(Trace("V(out)", [2., 1., 0.]))
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "divider.raw")
            raw.save(path)
            trace = RawRead(path).get_trace("V(out)")
            self.assertEqual(trace.get_point_at(3.), 1.5)
            self.assertEqual(trace.get_point_at(0.), 0.)

    def test_write_raw_descending(self) -> None:
        axis = [4., 2., 0.]
        with tempfile.TemporaryDirectory() as directory:
            raw_files = []
            for name, values in (("first", [16., 4., 0.]), ("second", [8., 2., 0.])):
                path = os.path.join(directory, f"{name}.raw")
                raw = RawWrite(fastacces=False)
                raw.add_trace(Trace("V1", axis, "voltage", "double"))
                raw.add_trace(Trace(f"V({name})", values))
                raw.save(path)
                raw_files.append(RawRead(path))

            combined = RawWrite(fastacces=False)
            combined.add_traces_from_raw(raw_files[0], "V(first)")
            combined.add_traces_from_raw(raw_files[1], "V(second)", force_axis_alignment=True)
            output_path = os.path.join(directory, "combined.raw")
            combined.save(output_path)

            result = RawRead(output_path)
            np.testing.assert_array_equal(result.get_axis(), axis)
            np.testing.assert_array_equal(result.get_wave("V(first)"), [16., 4., 0.])
            np.testing.assert_array_equal(result.get_wave("V(second)"), [8., 2., 0.])

    def equal_raw_files(self, file1, file2):
        raw1 = RawRead(file1)
        raw2 = RawRead(file2)
        # Test that it has the same information on header except for date and filename
        for param in raw1.get_raw_properties():
            if param in ["Date", "Filename", "No. Variables", "No. Points"]:
                continue
            if (param not in raw1.raw_params) and (param not in raw2.raw_params):
                continue
            self.assertSetEqual(set(raw1.raw_params[param]), set(raw2.raw_params[param]),f"Parameter {param} is the same")

        self.assertEqual(raw1.nVariables, raw2.nVariables, "Number of variables is the same")
        # Due to different configurations, the amount of points might slightly differ,
        same_length = raw1.nPoints == raw2.nPoints

        # Compare Vectors
        for trace_name in raw1.get_trace_names():
            trace1 = raw1.get_trace(trace_name)
            trace2 = raw2.get_trace(trace_name)
            axis1 = raw1.get_trace(0)
            axis2 = raw2.get_trace(0)
            self.assertEqual(trace1.numerical_type, trace2.numerical_type, "Traces of the same numerical type")
            if isinstance(trace1, TraceRead) and isinstance(trace2, TraceRead):
                # print(f"Trace type {trace_name} is {trace1.whattype} and {trace2.whattype}")
                self.assertEqual(trace1.whattype, trace2.whattype, "Traces of the same kind")
                # Same length
                if same_length:
                    self.assertEqual(len(trace1), len(trace2), f"Trace {trace_name} has the same length")
                else:
                    # Can only compare to the size of the axis
                    self.assertEqual(len(trace1), len(axis1), "size of the wave1 is the same as its axis")
                    self.assertEqual(len(trace2), len(axis2), "size of the wave2 is the same as its axis")
            elif isinstance(trace1, Axis) and isinstance(trace2, Axis):
                # Same length
                if same_length:
                    self.assertEqual(len(trace1), len(trace2), f"Trace {trace_name} has the same length")
                else:
                    print(f"Warning: Number of points differ: {raw1.nPoints} vs {raw2.nPoints}")
                    print("This is expected if the raw files were generated with different parameters.")
                    axis1 = trace1
                    axis2 = trace2
                    self.assertAlmostEqual(axis1[0], axis2[0], places=5, msg="First points are the same")
                    self.assertAlmostEqual(axis1[-1], axis2[-1], places=5, msg="Last points are the same")
                    # Compare the linearity of the axis, if they are linear, we can compare the first and last point
                    traces_are_equal = axis_are_equal(axis1, axis2, max_diff=1e-12,
                                                      max_diff_pct=0.01)  # 1% of the length of the axis
                    self.assertTrue(traces_are_equal, msg="Axis data is the same within tolerance")

            else:
                self.fail(f"Trace {trace_name} is of different types: {type(trace1)} and {type(trace2)}")
            #print(f"Comparing trace {trace_name} with {len(trace1)} points")
            # self.assertListEqual(list(trace1.data), list(trace2.data), "Traces are the same")

    def _delete_temp_files(self):
        """Delete all files in the temp folder"""
        if not os.path.exists(temp_dir):
            # if the temp_dir does not exist, there is nothing to delete
            return
        for filename in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
            except Exception as e:
                print(f'Failed to delete {file_path}. Reason: {e}')

    def setUp(self):
        """Delete all files in the temp folder before each test"""
        self._delete_temp_files()

    def tearDown(self):
        """Delete all files in the temp folder after each test"""
        self._delete_temp_files()
                
    def test_tran_file(self):
        LW = RawWrite(fastacces=False)
        tx = Trace('time', np.arange(0.0, 3e-3, 997E-11))
        vy = Trace('N001', np.sin(2 * np.pi * tx.data * 10000))
        vz = Trace('N002', np.cos(2 * np.pi * tx.data * 9970))
        LW.add_trace(tx)
        LW.add_trace(vy)
        LW.add_trace(vz)
        LW.save(temp_dir + "two_freqs.raw")
        self.equal_raw_files(golden_dir + "two_freqs.raw", temp_dir + "two_freqs.raw")

    def test_axis_sync(self):  # Test axis sync
        LW = RawWrite()
        tx = Trace('time', np.arange(0.0, 3e-3, 997E-11))
        vy = Trace('N001', np.sin(2 * np.pi * tx.data * 10000))
        vz = Trace('N002', np.cos(2 * np.pi * tx.data * 9970))
        LW.add_trace(tx)
        LW.add_trace(vy)
        LW.add_trace(vz)
        LR = RawRead(testfiles_dir + "testfile.raw")
        LW.add_traces_from_raw(LR, ('V(out)',), force_axis_alignment=True)
        LW.save(temp_dir + "merge.raw")
        self.equal_raw_files(golden_dir + "merge.raw", temp_dir + "merge.raw")
        test = """
        equal = True
        for ii in range(len(tx)):
            if t[ii] != tx[ii]:
                print(t[ii], tx[ii])
                equal = False
        print(equal)

        v = LR.get_trace('N001')
        max_error = 1.5e-12
        for ii in range(len(vy)):
            err = abs(v[ii] - vy[ii])
            if err > max_error:
                max_error = err
                print(v[ii], vy[ii], v[ii] - vy[ii])
        print(max_error)
        """

    def test_write_ac(self):
        LW = RawWrite()
        LR = RawRead(testfiles_dir + "PI_Filter.raw")
        LR1 = RawRead(testfiles_dir + "PI_Filter_resampled.raw")
        LW.add_traces_from_raw(LR, ('V(N002)',))
        LW.add_traces_from_raw(LR1, 'V(N002)', rename_format='N002_resampled', force_axis_alignment=True)
        LW.flag_fastaccess = False
        LW.save(temp_dir + "PI_filter_rewritten.raw")
        self.equal_raw_files(golden_dir + "PI_filter_rewritten.raw", temp_dir + "PI_filter_rewritten.raw")
        LW.flag_fastaccess = True
        LW.save(temp_dir + "PI_filter_rewritten_fast.raw")
        self.equal_raw_files(golden_dir + "PI_filter_rewritten_fast.raw", temp_dir + "PI_filter_rewritten_fast.raw")

    def test_read_again(self):
        """The values, the types and the flags are right after writing and reading"""
        freq = np.logspace(0, 3, 31)
        time = np.linspace(0, 1e-3, 50)
        volts = np.linspace(0, 5, 11)
        cases = [  # axis, values of the traces, type of the second trace, flags, relative accuracy
            (Trace('frequency', freq, numerical_type='complex'), 1 / (1 + 1j * freq / 100), 'complex', ['complex'], 1e-15),
            (Trace('time', time), np.sin(2e4 * time), 'real', ['real'], 1e-6),
            (Trace('time', time), np.sin(2e4 * time), 'double', ['real', 'double'], 1e-15),
            (Trace('v1', volts), volts / 2, 'real', ['real'], 1e-6),
        ]
        for axis, values, numerical_type, flags, accuracy in cases:
            for fastaccess in (True, False):
                with self.subTest(axis=axis.name, type=numerical_type, fastaccess=fastaccess), \
                        tempfile.TemporaryDirectory() as directory:
                    LW = RawWrite(fastacces=fastaccess)
                    LW.add_trace(axis)
                    LW.add_trace(Trace('V(in)', values))  # the default type before and after the other type
                    LW.add_trace(Trace('V(out)', values / 2, numerical_type=numerical_type))
                    LW.add_trace(Trace('V(ref)', values / 3))
                    path = os.path.join(directory, "read_again.raw")
                    LW.save(path)
                    LR = RawRead(path)
                    np.testing.assert_allclose(LR.get_trace(0).get_wave(), axis.data, rtol=1e-15)
                    for name, factor, rtol in (('V(in)', 1, 1e-6), ('V(out)', 2, accuracy), ('V(ref)', 3, 1e-6)):
                        trace = LR.get_trace(name)
                        np.testing.assert_allclose(trace.get_wave() * factor, values, rtol=rtol)
                        self.assertEqual(trace.numerical_type, numerical_type)  # one type for all traces of a file
                    # LTspice has no fast access for complex data
                    fast_flag = ['fastaccess'] if fastaccess and numerical_type != 'complex' else []
                    self.assertEqual(LR.get_raw_property('Flags').split(), flags + fast_flag)

    def test_complex_trace_needs_a_complex_axis(self):
        LW = RawWrite(plot_name='AC Analysis')
        LW.add_trace(Trace('frequency', np.logspace(0, 3, 4), numerical_type='double'))
        with self.assertRaises(ValueError):
            LW.add_trace(Trace('V(out)', np.ones(4) * 1j, numerical_type='complex'))

    def test_write_tran(self):
        LR = RawRead(testfiles_dir + "TRAN - STEP.raw")
        LW = RawWrite()
        LW.add_traces_from_raw(LR, ('V(out)', 'I(C1)'))
        LW.flag_fastaccess = False
        LW.save(temp_dir + "TRAN - STEP0_normal.raw")
        self.equal_raw_files(golden_dir + "TRAN - STEP0_normal.raw", temp_dir + "TRAN - STEP0_normal.raw")
        LW.flag_fastaccess = True
        LW.save(temp_dir + "TRAN - STEP0_fast.raw")
        self.equal_raw_files(golden_dir + "TRAN - STEP0_fast.raw", temp_dir + "TRAN - STEP0_fast.raw")

    def test_combine_tran(self):

        LW = RawWrite()
        for tag, raw in (
                ("AD820_15", testfiles_dir + "Batch_Test_AD820_15.raw"),
                # ("AD820_10", testfiles_dir + "Batch_Test_AD820_10.raw"),
                ("AD712_15", testfiles_dir + "Batch_Test_AD712_15.raw"),
                # ("AD712_10", testfiles_dir + "Batch_Test_AD712_10.raw"),
                # ("AD820_5", testfiles_dir + "Batch_Test_AD820_5.raw"),
                # ("AD712_5", testfiles_dir + "Batch_Test_AD712_5.raw"),
        ):
            LR = RawRead(raw)
            LW.add_traces_from_raw(LR, ("V(out)", "I(R1)"), add_tag=tag, force_axis_alignment=True)
        LW.flag_fastaccess = False
        LW.save(temp_dir + "Batch_Test_Combine.raw")
        self.equal_raw_files(golden_dir + "Batch_Test_Combine.raw", temp_dir + "Batch_Test_Combine.raw")

    @staticmethod
    def _write_line(filename, time, name, slope):
        """Writes a raw file with a single trace, which is proportional to the time"""
        time = np.array(time, dtype=float)
        raw = RawWrite(fastacces=False)
        raw.add_trace(Trace('time', time))
        raw.add_trace(Trace(name, slope * time))
        raw.save(filename)
        return RawRead(filename)

    def test_axis_alignment_keeps_all_points(self):
        """The new axis has the points of both files, and the traces are interpolated to it"""
        for time1, time2, expected in (
                ([0, 1, 2, 3], [0, 1, 2, 3], [0, 1, 2, 3]),
                ([0, 1, 2, 3], [0, 0.5, 3], [0, 0.5, 1, 2, 3]),
                ([0, 1, 2, 4], [0, 0.5, 1.5, 4], [0, 0.5, 1, 1.5, 2, 4]),
                # These end at different times, only the common part is kept.
                # In the second one, the new axis is different but has the same length as the existing one.
                ([0, 1, 2, 3], [0, 2, 5], [0, 1, 2, 3]),
                ([0, 1, 2, 4], [0, 0.5, 2.5], [0, 0.5, 1, 2, 2.5]),
                ([0, 1, 4, 5], [0, 0.5, 2], [0, 0.5, 1, 2]),
        ):
            with self.subTest(time1=time1, time2=time2):
                raw1 = self._write_line(temp_dir + "line1.raw", time1, 'V(a)', 3)
                raw2 = self._write_line(temp_dir + "line2.raw", time2, 'V(b)', 5)
                LW = RawWrite(fastacces=False)
                LW.add_traces_from_raw(raw1, 'V(a)')
                LW.add_traces_from_raw(raw2, 'V(b)', force_axis_alignment=True)
                LW.save(temp_dir + "lines.raw")
                merged = RawRead(temp_dir + "lines.raw")
                expected = np.array(expected)
                np.testing.assert_allclose(merged.get_axis(), expected)
                np.testing.assert_allclose(merged.get_wave('V(a)'), 3 * expected)
                np.testing.assert_allclose(merged.get_wave('V(b)'), 5 * expected)

    def test_axis_alignment_step(self):
        """The requested step is imported, and the source file object is not changed"""
        LR = RawRead(testfiles_dir + "TRAN - STEP.raw")
        LW = RawWrite(fastacces=False)
        LW.add_traces_from_raw(LR, 'V(out)')
        LW.add_traces_from_raw(LR, 'V(out)', step=2, add_tag='step2', force_axis_alignment=True)
        self.assertEqual('V(out)', LR.get_trace('V(out)').name)
        LW.save(temp_dir + "two_steps.raw")
        merged = RawRead(temp_dir + "two_steps.raw")
        time = merged.get_axis()
        for name, step in (('V(out)', 0), ('V(out_step2)', 2)):
            expected = np.interp(time, LR.get_axis(step), LR.get_wave('V(out)', step))
            np.testing.assert_allclose(merged.get_wave(name), expected, rtol=1e-5, atol=1e-6)

    @unittest.skipIf(skip_ltspice_tests, "Skip if not in windows environment")
    def test_task_iterators(self):
        """
        @note   inits class
        """
        print("Starting test_batch_test")
        from spicelib.simulators.ltspice_simulator import LTspice
        from spicelib import SpiceEditor, SimRunner
        # prepare
        editor = SpiceEditor(testfiles_dir + "Batch_Test.net")
        runner = SimRunner(parallel_sims=4, output_folder="./temp", simulator=LTspice)
        editor.set_parameters(res=0, cap=100e-6)
        for r2_value in ('1k', '2k', '4k'):
            editor.set_component_value('R2', r2_value)  # Modifying the value of a resistor
            runner.run(editor)

        for task in runner.tasks():
            self.assertTrue(hasattr(task, 'edits'), "edits dictionary exist on the task")
            self.assertEqual(3, len(task.edits), "All three edits were done")
            self.assertEqual('res', task.edits[0].name, "Updated res")
            self.assertEqual(0, task.edits[0].value, "Updated res")
            self.assertEqual('cap', task.edits[1].name, "Updated cap")
            self.assertEqual(100e-6, task.edits[1].value, "Updated cap")
            self.assertEqual('R2', task.edits[2].name, "Updated R2")
            self.assertEqual(0, task.edits['res'].value, "Access by name is working")
            self.assertEqual(0.0001, task.edits['cap'].value, "Access by name is working")
            self.assertIn(task.edits['R2'].value, ('1k', '2k', '4k'), "Access by name is working")

        count = 0
        for task in runner.tasks({'R2': ['1k', '4k']}):
            self.assertEqual(3, len(task.edits), "All three edits were done")
            self.assertEqual('R2', task.edits[2].name, "Updated R2")
            self.assertIn(task.edits['R2'].value, {'1k', '4k'}, "Access by name is working")
            count += 1
        self.assertEqual(2, count, "One task was retrieved")

        filter_func = lambda x: x.edits[2].value == '4k'
        count = 0
        for task in runner.tasks(filter_func):
            self.assertEqual('R2', task.edits[2].name, "Updated R2")
            self.assertEqual('4k', task.edits[2].value, "Updated R2")
            count += 1
        self.assertEqual(1, count, "One task was retrieved")

    @unittest.skipIf(skip_ltspice_tests, "Skip if not in windows environment")
    def test_create_raw_file_with_filter(self):
        """
        @note   inits class
        """
        print("Starting test_batch_test")
        from spicelib.simulators.ltspice_simulator import LTspice
        from spicelib import SpiceEditor, SimRunner
        # prepare
        editor = SpiceEditor(testfiles_dir + "Batch_Test.net")
        runner = SimRunner(parallel_sims=4, output_folder="./temp", simulator=LTspice)
        editor.set_parameters(res=0, cap=100e-6)
        for r2_value in ('1k', '5k', '10k'):
            editor.set_component_value('R2', r2_value)  # Modifying the value of a resistor
            runner.run(editor)

        runner.wait_completion()
        runner.create_raw_file_with(temp_dir + "raw_created_from_runner.raw", ("V(out)", "I(R1)"),
                                    {'R2': ('5k', '10k')})
        self.equal_raw_files(golden_dir + "raw_created_from_runner.raw", temp_dir + "raw_created_from_runner.raw")


# ------------------------------------------------------------------------------
if __name__ == "__main__":
    print("Starting tests on raw_write")
    unittest.main(failfast=True)
    print("Tests completed on raw_write")
# ------------------------------------------------------------------------------
