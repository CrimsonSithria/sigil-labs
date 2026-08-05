"""setuptools entry — post-install refreshes cloud.md, AGENTS.md, harness skills."""

from __future__ import annotations

from setuptools import setup
from setuptools.command.develop import develop
from setuptools.command.install import install


def _run_hook() -> None:
    try:
        from sigil.setup_docs import post_install_hook

        post_install_hook()
        print("sigil: updated cloud.md / AGENTS.md / agent.md and installed harness skills")
    except Exception as e:
        print(f"sigil: setup hook skipped: {e}")


class InstallWithDocs(install):
    def run(self) -> None:
        install.run(self)
        _run_hook()


class DevelopWithDocs(develop):
    def run(self) -> None:
        develop.run(self)
        _run_hook()


_cmdclass: dict = {
    "install": InstallWithDocs,
    "develop": DevelopWithDocs,
}

try:
    from setuptools.command.editable_wheel import editable_wheel

    class EditableWheelWithDocs(editable_wheel):
        def run(self) -> None:
            editable_wheel.run(self)
            _run_hook()

    _cmdclass["editable_wheel"] = EditableWheelWithDocs
except Exception:
    pass

setup(cmdclass=_cmdclass)
