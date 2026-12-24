"""A stand-in for OrcaSlicer's embedded `orca` module, enough to load and drive the plugin in tests."""
import sys
import tempfile
import types
from types import SimpleNamespace as NS

orca = types.ModuleType("orca")
orca.registered = []
orca.permissions = {}
orca.windows = []
orca.language = "pl_PL"
_storage = tempfile.mkdtemp(prefix="orca_ai_test_")


class _Base:
    pass


class PagesBase(_Base):
    def __init__(self):
        self.posted = []

    def post_message(self, data):
        self.posted.append(data)


class ScriptBase(_Base):
    pass


class ExecutionResult:
    def __init__(self, ok, msg):
        self.ok, self.message = ok, msg

    @staticmethod
    def success(message="", data=""):
        return ExecutionResult(True, message)


orca.pages = NS(PagesPluginCapabilityBase=PagesBase)
orca.script = NS(ScriptPluginCapabilityBase=ScriptBase)
orca.ExecutionResult = ExecutionResult
orca.base = object
orca.plugin = lambda cls: (orca.registered.append(("package", cls)), cls)[1]
orca.register_capability = lambda cls: orca.registered.append(("capability", cls))
orca.request_permissions = lambda **kw: orca.permissions.update(kw)


class _Preset:
    def __init__(self, name, dirty=False):
        self.name, self.is_dirty = name, dirty


_values = {"retraction_length": [0.8], "nozzle_temperature": [245, 245], "layer_height": 0.2,
           "machine_start_gcode": "G28\n" * 400, "filament_type": ["PETG"]}
_bundle = NS(
    current_printer_preset=lambda: _Preset("Voron 2.4 0.4 nozzle"),
    current_process_preset=lambda: _Preset("0.20mm Standard", True),
    current_filament_preset_names=lambda: ["Generic PETG"],
    current_filament_presets=lambda: [_Preset("Generic PETG")],
    full_config_keys=lambda: list(_values),
    full_config_value=lambda k: _values[k],
)
_vol = NS(bounding_box=lambda: NS(size=(20.0, 20.0, 10.0)), is_manifold=lambda: True)
_obj = NS(name="cube.stl", instance_count=lambda: 1, volume_count=lambda: 1, volume=lambda i: _vol)


class Window:
    def __init__(self, html, title, width, height, on_message, on_close):
        self.html, self.title, self.on_message, self.on_close = html, title, on_message, on_close
        self.posted, self.open = [], True

    def post(self, data):
        self.posted.append(data)

    def is_open(self):
        return self.open

    def close(self):
        self.open = False
        self.on_close()


def _create_window(html, title="OrcaSlicer", width=820, height=600, on_message=None, on_close=None):
    w = Window(html, title, width, height, on_message, on_close)
    orca.windows.append(w)
    return w


orca.host = NS(
    app_info=lambda: {"version": "2.5.4", "language": orca.language},  # 2.5.4 has no app_language()
    preset_bundle=lambda: _bundle,
    model=lambda: NS(objects=lambda: [_obj]),
    plugin=NS(storage=lambda: _storage),
    ui=NS(create_window=_create_window),
)

sys.modules["orca"] = orca
