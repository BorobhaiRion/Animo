"""Formulas must work with no LaTeX installed and no network."""

import pytest
from clawkit import RED, YELLOW, Axes, BarChart, MathTex, Tex, config, formula
from clawkit.formulas import FormulaError


@pytest.fixture(autouse=True)
def media(tmp_path):
    old, config.media_dir = config.media_dir, tmp_path
    yield
    config.media_dir = old


@pytest.mark.parametrize("latex", [
    r"a^2+b^2=c^2", r"\frac{1}{2}=\frac{2}{4}", r"\int_0^1 x^2\,dx=\frac13", r"\text{slope}=\frac{\Delta y}{\Delta x}",
    r"\begin{bmatrix}2&0\\0&1\end{bmatrix}", r"x &= 4 \\ y &= 5", r"\displaystyle\sum_{n=1}^{\infty}\frac{1}{n^2}",
    r"\mathbf{F}=m\vec{a}", r"C_6H_{12}O_6", r"\lim_{h \to 0}", r"30^\circ", r"\left(\frac{a}{b}\right)",
    r"\begin{align*}a&=b\\c&=d\end{align*}", r"\pm\sqrt{b^2-4ac}", r"\hat{\imath}\times\hat{\jmath}", r"P(A \mid B)",
])
def test_common_formulas_draw_something(latex):
    assert MathTex(latex).width > 0.1


def test_parts_match_the_strings():
    formula = MathTex("a^2", "+", "b^2", "=", "c^2")
    assert [len(part) for part in formula] == [2, 1, 2, 1, 2]


def test_parts_do_not_change_the_spacing():
    assert MathTex("a^2", "+", "b^2").width == pytest.approx(MathTex("a^2+b^2").width, rel=0.02)


def test_fraction_bar_and_root_stay_with_their_part():
    assert [len(p) for p in MathTex("x", "=", r"\frac{-b \pm \sqrt{b^2-4ac}}{2a}")] == [1, 1, 14]


def test_color_one_part():
    formula = MathTex("a", "+", "b")
    formula[2].set_color(YELLOW)
    assert formula[2][0].get_color() == YELLOW and formula[0][0].get_color() != YELLOW


def test_color_map_and_part_lookup():
    formula = MathTex(r"\frac{a}{b}+c", tex_to_color_map={"b": RED})
    assert len(formula.get_part_by_tex("b")) == 1
    colors = [m.get_color() for m in formula.family_members_with_points()]
    assert colors.count(RED) == 1


def test_text_mode_and_numbered_axes():
    assert Tex(r"Hello $x^2$ world").width > 1
    assert Axes(x_range=[0, 3, 1], y_range=[0, 3, 1], axis_config={"include_numbers": True}).width > 1
    assert BarChart([1, 2], bar_names=["a", "b"]).width > 1


def test_broken_formula_gives_a_clear_error():
    with pytest.raises(FormulaError, match="Cannot render formula"):
        MathTex(r"\notacommand{x}")


@pytest.mark.parametrize("latex", [r"\frac{x}{2}", r"\sqrt{x+1}", r"\overline{AB}", r"a \over b"])
def test_bars_are_visible(latex):
    bars = [m for m in MathTex(latex).family_members_with_points() if m.width > 6 * m.height]
    assert bars and all(m.get_fill_opacity() == 1 for m in bars)


@pytest.mark.parametrize("latex, letters", [("16.7%", 5), (r"16.7\%", 5), (r"50% = \frac{1}{2}", 7)])
def test_a_percent_sign_is_not_a_comment(latex, letters):
    assert len(MathTex(latex)[0]) == letters


def test_joining_words_are_words():
    f = formula("P = 5", "and", "Q = 5")
    assert len(f) == 3 and len(f[1]) == 3
    assert f[1].get_left()[0] - f[0].get_right()[0] > 0.1
