"""Ferry operator abstractions.

This package defines the FerryOperator Protocol and operator implementations.
WSFOperator is the sole v1 implementation. Python Protocol (structural subtyping)
is used instead of ABC to avoid import coupling (NFR-extensibility.1).
"""

from charon.operators.protocol import FerryOperator

__all__ = ["FerryOperator"]
