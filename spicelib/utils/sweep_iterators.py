# -------------------------------------------------------------------------------
#
#  ███████╗██████╗ ██╗ ██████╗███████╗██╗     ██╗██████╗
#  ██╔════╝██╔══██╗██║██╔════╝██╔════╝██║     ██║██╔══██╗
#  ███████╗██████╔╝██║██║     █████╗  ██║     ██║██████╔╝
#  ╚════██║██╔═══╝ ██║██║     ██╔══╝  ██║     ██║██╔══██╗
#  ███████║██║     ██║╚██████╗███████╗███████╗██║██████╔╝
#  ╚══════╝╚═╝     ╚═╝ ╚═════╝╚══════╝╚══════╝╚═╝╚═════╝
#
# Name:        sweep_iterators.py
# Purpose:     Iterators to use for sweeping values
#
# Author:      Nuno Brum (nuno.brum@gmail.com)
#
# Created:     24-07-2020
# License:     refer to the LICENSE file
#
# -------------------------------------------------------------------------------

import math
from collections.abc import Iterable

__author__ = "Nuno Canto Brum <nuno.brum@gmail.com>"
__copyright__ = "Copyright 2021, Fribourg Switzerland"

__all__ = ['sweep', 'sweep_n', 'sweep_log', 'sweep_log_n']


class BaseIterator:
    """Common implementation to all Iterator classes"""

    def __init__(self, /, start: int | float, step: int | float, count: int = 1):
        if not isinstance(count, int):
            raise TypeError("Parameter count must be an integer")
        if count < 2:
            raise ValueError("Point count must be at least 2")
        if not math.isfinite(start) or not math.isfinite(step):
            raise ValueError("Sweep parameters must be finite")
        self.start = start
        self.step = step
        self.count = count
        self.niter = 0
        self.finished = False

    def __iter__(self):
        self.finished = False
        self.niter = 0
        return self

    def __next__(self):
        if self.niter < self.count:
            val = self.start + self.niter * self.step
            self.niter += 1
            return val
        else:
            self.finished = True
            raise StopIteration


class sweep(BaseIterator):
    """
    Generator function to be used in sweeps.
    Advantages towards the range python built-in functions
    - Supports floating point arguments
    - Supports both up and down sweeps
    Usage:
        >>> list(sweep(0.3, 1.1, 0.2))
        [0.3, 0.5, 0.7, 0.9000000000000001, 1.1]
        >>> list(sweep(15, -15, 2.5))
        [15.0, 12.5, 10.0, 7.5, 5.0, 2.5, 0.0, -2.5, -5.0, -7.5, -10.0, -12.5, -15.0]
    """
    def __init__(self, start: int | float, stop: int | float | None = None,
                 step: int | float = 1):
        assert step != 0, "Step cannot be 0"
        if stop is None:
            if isinstance(start, int):
                stop = start
                start = 0
            else:
                raise ValueError("When using just one parameter, it has to be an integer")
        else:
            if step < 0 and start < stop:
                # The sign of the step determines whether it counts up or down.
                start, stop = stop, start
            elif step > 0 and stop < start:
                step = - step  # In this case invert the sigh

        count = int((stop - start) / step + 1)
        super().__init__(start, step, count)


def sweep_n(start: int | float, stop: int | float, count: int) -> Iterable[float]:
    """Helper function.
    Generate exactly N points (N >= 2) between distinct start and stop values,
    including both endpoints.
    Advantages towards the range python built-in functions
    - Supports floating point arguments
    - Supports both up and down sweeps
    Usage:
        >>> list(sweep_n(0.3, 1.1, 5))
        [0.3, 0.5, 0.7, 0.9000000000000001, 1.1]
        >>> list(sweep_n(15, -15, 13))
        [15.0, 12.5, 10.0, 7.5, 5.0, 2.5, 0.0, -2.5, -5.0, -7.5, -10.0, -12.5, -15.0]
        """
    if count < 2:
        raise ValueError("Point count must be at least 2")
    step = (stop - start) / (count - 1)
    return BaseIterator(start, step, count)


class sweep_log(BaseIterator):
    """
    Generator function to be used in logarithmic sweeps.
    Advantages towards the range python built-in functions

    - Supports floating point arguments
    - Supports both up and down sweeps.
    Usage:
        >>> list(sweep_log(0.1, 11e3, 10))
        [0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0]
        >>> list(sweep_log(1000, 1, 2))
        [1000, 500.0, 250.0, 125.0, 62.5, 31.25, 15.625, 7.8125, 3.90625, 1.953125]
    """
    def __init__(self, start: int | float, stop: int | float,
                 step: int | float | None = 10):
        assert isinstance(start, (int, float)) and isinstance(stop, (int, float)), \
            "Start and stop must be numbers"
        assert step is not None, "Step cannot be None"
        assert step != 1 and step > 0, "Step must be higher than 0 and not 1"
        if start < stop and step < 1:
            start, stop = stop, start
        elif stop < start and step > 1:
            step = 1/step
        count = int(math.log(stop / start, step)) + 1
        super().__init__(start, step, count)

    def __next__(self):
        if self.niter < self.count:
            val = self.start * (self.step ** self.niter)
            self.niter += 1
            return val
        else:
            self.finished = True
            raise StopIteration


class sweep_log_n(BaseIterator):
    """Helper function.
    Generator function that generates a 'count' number of points between a start and a stop interval.
    Advantages towards the range python built-in functions
    - Supports floating point arguments
    - Supports both up and down sweeps
    Usage:
        >>> list(sweep_log_n(1, 10, 6))
        [1.0, 1.5848931924611136, 2.5118864315095806, 3.9810717055349736, 6.309573444801934, 10.000000000000004]
        >>> list(sweep_log_n(10, 1, 5))
        [1.0, 0.5623413251903491, 0.31622776601683794, 0.17782794100389226, 0.09999999999999999]
        """
    def __init__(self, start: int | float, stop: int | float | None, number_of_elements: int):
        assert isinstance(start, (int, float)) and isinstance(stop, (int, float)), \
            "Start and stop must be numbers"
        step = math.exp(math.log(stop / start) / (number_of_elements - 1))
        assert step != 0, "Step cannot be 0"
        super().__init__(start, step, number_of_elements)

    def __next__(self):
        if self.niter < self.count:
            val = self.start * (self.step ** self.niter)
            self.niter += 1
            return val
        else:
            self.finished = True
            raise StopIteration


if __name__ == "__main__":

    print("list(sweep(10))", list(sweep(10)))
    print("list(sweep(1, 8))", list(sweep(1, 8)))
    print("list(sweep(2, 8, 2))", list(sweep(2, 8, 2)))
    print("list(sweep(2, 8, -2))", list(sweep(2, 8, -2)))
    print("list(sweep(8, 2, 2))", list(sweep(8, 2, 2)))
    print("list(sweep(0.3, 1.1, 0.2))", list(sweep(0.3, 1.1, 0.2)))
    print("list(sweep(15, -15, 2.5))", list(sweep(15, -15, 2.5)))
    print("list(sweep(-2, 2, 2))", list(sweep(-2, 2, 2)))
    print("list(sweep(-2, 2, -2))", list(sweep(-2, 2, -2)))
    print("list(sweep(2, -2, 2))", list(sweep(2, -2, 2)))
    print("list(sweep(2, -2, -2))", list(sweep(2, -2, -2)))
    print("list(sweep_n(0.3, 1.1, 5))", list(sweep_n(0.3, 1.1, 5)))
    print("list(sweep_n(15, -15, 13))", list(sweep_n(15, -15, 13)))
    print("list(sweep_log(0.1, 11e3, 10))", list(sweep_log(0.1, 11e3, 10)))
    print("list(sweep_log(1000, 1, 2))", list(sweep_log(1000, 1, 2)))
    print("list(sweep_log_n(1, 10, 6))", list(sweep_log_n(1, 10, 6)))
    print("list(sweep_log_n(10, 1, 5))", list(sweep_log_n(10, 1, 5)))
