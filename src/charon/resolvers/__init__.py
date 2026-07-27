"""Terminal resolution components.

This package contains the OriginResolver and DestinationResolver, responsible
for mapping device GPS and spoken user input to official WSF terminal IDs.
"""

from charon.resolvers.destination import DestinationResolver
from charon.resolvers.origin import OriginResolver

__all__ = ["DestinationResolver", "OriginResolver"]
