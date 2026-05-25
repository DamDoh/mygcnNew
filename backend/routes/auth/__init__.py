"""
GCN Auth routes package.

The shared ``APIRouter`` instance lives in ``_handlers.py`` together with
the Pydantic request models, country data, and any handlers not yet
extracted. Each focused sub-module imports that router and decorates its
endpoints on it, so all auth routes still share the same ``/auth`` prefix.

Endpoint groups:

* ``email``           – /register, /login, /me, /logout, /refresh,
                        /csrf, /session, /change-password
* ``oauth``           – /google, /apple, /apple/callback,
                        /oauth/callback (legacy), /complete-profile,
                        /google/callback, /facebook/callback
* ``phone``           – /phone/login, /phone/register, /phone/link
* ``passkey``         – /passkey/register/start, /finish,
                        /passkey/login/start, /finish,
                        /passkey/credentials (GET, DELETE)
* ``password_reset``  – /forgot-password, /reset-password
* ``two_factor``      – /2fa/setup, /verify, /verify-login,
                        /backup-codes, /regenerate-backup-codes, /disable
* ``countries``       – /country-codes, /countries

To extract another group later, copy this pattern:

    # routes/auth/<group>.py
    from ._handlers import router  # shared APIRouter
    # ... handlers here ...

Then add ``from . import <group>  # noqa: F401`` below so the decorators
register their routes on the shared router at import time.

Public import surface is unchanged::

    from routes.auth import router

works exactly as it did before the split.
"""

from ._handlers import router  # noqa: F401  (re-export — registers any handlers still in _handlers)

# Importing each sub-module triggers its @router decorators and registers
# the endpoints on the shared router. Order doesn't matter functionally.
from . import email           # noqa: F401
from . import oauth           # noqa: F401
from . import phone           # noqa: F401
from . import passkey         # noqa: F401
from . import password_reset  # noqa: F401
from . import two_factor      # noqa: F401
from . import countries       # noqa: F401

__all__ = ["router"]
