"""The AI pipeline averages the vectors of a scan's frames into one face vector."""
import math

import pytest

from pipeline_client import average_embedding


def test_average_embedding_is_unit_length_mean():
    v = average_embedding([[1.0, 0.0], [0.0, 1.0]])
    assert v == pytest.approx([1 / math.sqrt(2), 1 / math.sqrt(2)], abs=1e-4)
    assert math.hypot(*v) == pytest.approx(1.0)


def test_average_embedding_refuses_empty():
    with pytest.raises(ValueError):
        average_embedding([])
