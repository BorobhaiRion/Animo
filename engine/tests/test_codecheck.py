"""Code that touches files, the network or other programs must be refused before it runs."""

import pytest
from worker.codecheck import CodeProblem, scene_class

SCENE = "from manim import *\nclass Video(Scene):\n    def construct(self):\n        {}\n"


@pytest.mark.parametrize("line", [
    "open('x.txt')", "exec('1')", "eval('1')", "__import__('os')", "getattr(self, 'x')", "np.load('x')",
    "np.savetxt('x', [1])", "manim.utils.os.system('dir')", "self.__class__.__bases__", "ImageMobject('C:/x.png')",
    "self.add_sound('x.wav')", "().__class__.__subclasses__()", "print.__self__", "config.media_dir", "globals()",
])
def test_refuses(line):
    with pytest.raises(CodeProblem, match="not allowed"):
        scene_class(SCENE.format(line))


@pytest.mark.parametrize("module", ["os", "sys", "subprocess", "socket", "urllib.request", "pathlib", "ctypes", "manimlib"])
def test_refuses_imports(module):
    for code in (f"import {module}", f"from {module} import *"):
        with pytest.raises(CodeProblem, match="importing"):
            scene_class(code + "\n" + SCENE.format("pass"))


def test_accepts_normal_scenes_and_returns_the_last_one():
    code = SCENE.format("self.play(Create(Circle()))") + "import math, numpy as np\nclass Second(Video):\n    pass\n"
    assert scene_class(code) == "Second"


def test_explains_syntax_errors_and_missing_scenes():
    with pytest.raises(CodeProblem, match="Line 1: syntax error"):
        scene_class("class Video(Scene")
    with pytest.raises(CodeProblem, match="No scene found"):
        scene_class("x = 1")
