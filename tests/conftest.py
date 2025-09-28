import sys
import types

if "longport" not in sys.modules:
    longport_module = types.ModuleType("longport")
    openapi_module = types.ModuleType("longport.openapi")

    class Config:  # pragma: no cover - simple stub for tests
        def __init__(self, *args, **kwargs):
            pass

        @classmethod
        def from_env(cls):
            return cls()

    class HttpClient:  # pragma: no cover - stub
        pass

    class QuoteContext:  # pragma: no cover - stub
        def __init__(self, *args, **kwargs):
            pass

    openapi_module.Config = Config
    openapi_module.HttpClient = HttpClient
    openapi_module.QuoteContext = QuoteContext
    longport_module.openapi = openapi_module

    sys.modules["longport"] = longport_module
    sys.modules["longport.openapi"] = openapi_module

if "dotenv" not in sys.modules:
    dotenv_module = types.ModuleType("dotenv")

    def load_dotenv(*args, **kwargs):  # pragma: no cover - stub for tests
        return None

    dotenv_module.load_dotenv = load_dotenv
    sys.modules["dotenv"] = dotenv_module
