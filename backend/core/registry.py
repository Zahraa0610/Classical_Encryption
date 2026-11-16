"""Auto-discovery: nobody edits a shared list.
- backend/ciphers/*.py  with a `module` attribute  -> a cipher
- backend/ciphers|labs|tools/*.py with a `blueprint` attribute -> extra endpoints"""
import importlib
import pkgutil


def _modules(package_name: str):
    package = importlib.import_module(package_name)
    for info in pkgutil.iter_modules(package.__path__):
        if not info.name.startswith("_"):
            yield importlib.import_module(f"{package_name}.{info.name}")


def load_ciphers() -> dict:
    found = {}
    for mod in _modules("ciphers"):
        cipher = getattr(mod, "module", None)
        if cipher is not None and cipher.id:
            found[cipher.id] = cipher
    return dict(sorted(found.items()))


def load_blueprints() -> list:
    found = []
    for mod in _modules("ciphers"):
        cipher = getattr(mod, "module", None)
        if cipher is not None and cipher.blueprint is not None:
            found.append(cipher.blueprint)
    for package in ("labs", "tools"):
        for mod in _modules(package):
            if getattr(mod, "blueprint", None) is not None:
                found.append(mod.blueprint)
    return found
