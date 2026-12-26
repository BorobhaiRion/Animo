"""Captions and formulas are compared with the picture. Every wrong sentence here comes from a real video."""

import pytest
from clawkit import GREEN, RED, atom, bars, config, funnel, graph, known, machine, outcomes, pairs, pie, set_shape, spin
from clawkit.geometry import text_of
from clawkit.layout import SHAPES, fit, regions
from test_parts import Fake
from generator.texts import correct_numbers
from worker.facts import corrections, find_wrong, value_of, wrong_sums
from worker.inspector import find_problems


@pytest.fixture(autouse=True)
def fresh(tmp_path):
    old, config.media_dir = config.media_dir, tmp_path
    set_shape()
    known.forget()
    yield
    known.forget()
    config.media_dir = old


@pytest.mark.parametrize("latex, value", [
    (r"\frac{6}{36}", 1 / 6), (r"16.7\%", 0.167), ("16.7%", 0.167), (r"2 \cdot 1.5^{5}", 15.1875), (r"\sqrt{16}", 4), ("1,000", 1000), ("5 000", 5000),
    (r"\frac{1}{2} \times \frac{1}{2}", 0.25), (r"5000 \div 1000", 5), (r"3^2 + 4^2", 25), (r"\left(2 + 3\right)\left(4\right)", 20), (r"\tfrac12", 0.5),
    ("P", None), (r"\frac{a}{2}", None), (r"\text{slope}", None), ("", None), (r"x^2", None), (r"\frac{1}{0}", None), ("9^{9^{9}}", None),
])
def test_reads_the_value_of_a_formula(latex, value):
    assert value_of(latex) == (None if value is None else pytest.approx(value))


@pytest.mark.parametrize("latex, wrong", [
    (r"P = \frac{6}{36} = \frac{1}{6} = 16.7", 1), (r"P = \frac{6}{36} = \frac{1}{6} = 16.7\%", 0), (r"3^2 + 4^2 = 5^2", 0), (r"3^2 + 4^2 = 6^2", 1),
    (r"\frac{1}{3} \approx 33\%", 0), (r"a^2 + b^2 = c^2", 0), (r"5x - 4 = 16", 0), (r"2^{10} = 1024", 0), (r"2 \cdot 1.5^5 \approx 15.2", 0),
    (r"900 \div 300 = 3", 0), (r"x = 4 \\ y = 5", 0), (r"3 < 4 = 5", 0), (r"1000 \rightarrow 5000", 0), (r"\pi \approx 3.14", 0),
])
def test_finds_wrong_sums(latex, wrong):
    assert len(wrong_sums(latex)) == wrong


def market():
    g = graph(lambda x: 10 - x / 2, x_range=(0, 12), y_range=(0, 12), x_label="quantity", y_label="price", color=RED, name="demand")
    return g, g.meet(g.add_curve(lambda x: 2 + x / 2, GREEN, name="supply"))  # they cross at quantity 8 and price 6


@pytest.mark.parametrize("sentence, wrong", [
    ("At E, the price is 7 and the quantity is 6.", 2), ("P = 7", 1), ("Q = 6", 1), ("P = 6", 0), ("At E, the price is 6 and the quantity is 8.", 0),
    ("The price starts at 10.", 0), ("Where they cross is the equilibrium.", 0), ("Here 9 quantity", 1),
    ("The demand curve slopes down.", 0), ("The demand curve slopes up.", 1), ("Supply rises with the price.", 0), ("Supply falls.", 1),
    ("The upward sloping line is supply.", 0), ("The upward sloping line is demand.", 1), ("Demand falls and supply rises.", 0),
    ("If demand is high, prices go up.", 0),
])
def test_captions_about_curves(sentence, wrong):
    market()
    assert len(find_wrong([sentence], [], known.things)) == wrong


def test_a_dot_knows_its_numbers():
    _, cross = market()
    assert f"The price is {cross.y} and the quantity is {cross.x}." == "The price is 6 and the quantity is 8."


def test_the_first_visit_after_the_crossing_is_right_too():
    g = graph(lambda x: 5 * x, x_range=(0, 12), x_label="visits", y_label="cost", name="single")
    g.meet(g.add_curve(lambda x: 30, name="member"))
    wrong = [len(find_wrong([s], [], known.things)) for s in ("From 7 visits on, both differ.", "Both cost 30 at 6 visits.", "Both cost 40 at 6 visits.")]
    assert wrong == [0, 0, 1]


@pytest.mark.parametrize("sentence, wrong", [
    ("Four electrons orbit the nucleus.", 0), ("It has eight electrons.", 1), ("The nucleus holds six protons and six neutrons.", 0),
    ("Carbon has 6 electrons.", 0), ("Five of the electrons move.", 0), ("It has 5 electrons.", 1), ("It can share 8 electrons.", 0),
])
def test_captions_about_an_atom(sentence, wrong):
    atom("carbon")
    assert len(find_wrong([sentence], [], known.things)) == wrong


@pytest.mark.parametrize("sentence, wrong", [
    ("So the chance is about 55 %.", 1), ("So the chance is one in six.", 0), ("So the chance is one in eleven.", 1), ("Six of 36 results are a 7.", 0),
    ("That is 16.7 percent.", 0), ("The other 83.3 percent miss.", 0), ("Two dice give 36 outcomes.", 0), ("There are 11 outcomes.", 1),
    ("Two of the dice are red.", 0), ("6 × 6 = 36", 0),
])
def test_captions_about_chances(sentence, wrong):
    outcomes(range(1, 7), range(1, 7), hit=7)
    assert len(find_wrong([sentence], [], known.things)) == wrong


def test_the_grid_writes_its_own_formula():
    dice = outcomes(range(1, 7), range(1, 7), hit=7)
    assert (dice.count, dice.total, dice.chance, dice.percent) == (6, 36, "1/6", "16.7%")
    assert find_wrong([], [dice.formula.tex_string], known.things) == []
    assert len(find_wrong([], [r"P = \frac{6}{11} = 54.5\%"], known.things)) == 1
    coins = outcomes(["H", "T"], ["H", "T"], ["H", "T"], hit="HHH")
    assert (coins.count, coins.total, coins.percent) == (1, 8, "12.5%")
    with pytest.raises(ValueError, match="never happens"):
        outcomes([1, 2], [1, 2], hit=9)


THINGS = {
    "atom": lambda: atom("oxygen"), "big atom": lambda: atom("Fe"), "funnel": lambda: funnel({"Applied": 200, "Interviewed": 40, "Hired": 5}),
    "steep funnel": lambda: funnel({"Saw the ad": 1_000_000, "Clicked": 20_000, "Bought something": 300, "Came back": 12}),
    "pairs": lambda: pairs([("A", "T"), ("G", "C"), ("T", "A"), ("C", "G")]), "machine": lambda: machine(["Light", "Water", "Air"], "Leaf", ["Sugar", "Oxygen"]),
    "one to one": lambda: machine("Milk", "Bacteria", "Yogurt"), "dice": lambda: outcomes(range(1, 7), range(1, 7), hit=7),
    "coins": lambda: outcomes(["Heads", "Tails"], ["Heads", "Tails"], hit="Heads Heads"), "one die": lambda: outcomes(range(1, 7), hit=lambda n: n > 4),
}


@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("name", THINGS)
def test_thing_is_tidy(name, shape):
    set_shape(shape)
    assert find_problems(Fake(fit(THINGS[name](), regions()["main"]))) == {}


def test_atoms_are_correct():
    for name, count in (("carbon", 6), ("Na", 11), ("26", 26), ("gold", 79)):
        element = atom(name)
        assert element.electron_count == element.protons == sum(element.per_shell) == count == sum(len(shell) for shell in element.electrons)
    with pytest.raises(ValueError, match="not known here"):
        atom("unobtainium")


def test_electrons_end_where_they_began():
    element = atom("carbon").scale(0.7).shift([2, 1, 0])
    before = element.get_all_points()
    animation = spin(element)
    animation.begin()
    animation.interpolate(0.4)
    assert abs(element.get_all_points() - before).max() > 0.5
    animation.interpolate(1)
    assert element.get_all_points() == pytest.approx(before, abs=1e-6)
    with pytest.raises(ValueError, match="is for an atom"):
        spin(pairs([("a", "b")]))


def test_a_curve_stops_at_the_edge_of_the_graph():
    g = graph(lambda x: 10 - x, x_range=(0, 10), y_range=(0, 10))
    steep = g.add_curve(lambda x: 2 * x)
    assert g.axes.p2c(steep.get_corner([1, 1, 0]))[:2] == pytest.approx([5, 10], abs=0.02)
    hyperbola = graph(lambda x: 1 / x if x else float("inf"), x_range=(-3, 3), y_range=(-4, 4))
    assert len(hyperbola.curve.get_subpaths()) == 2


@pytest.mark.parametrize("sentence, wrong", [
    ("Sleep is the biggest part.", 1), ("Free time is the biggest slice.", 0), ("Sport is the smallest slice.", 0), ("Work is the smallest.", 1),
    ("Sleep is the second biggest part.", 0), ("Sport takes the least time.", 0), ("The biggest part is fun.", 0), ("I spend 56 hours sleeping each week.", 0),
])
def test_captions_about_the_largest_and_smallest(sentence, wrong):
    bars({"Work": 40, "Sleep": 56, "Sport": 14, "Free time": 58})
    assert len(find_wrong([sentence], [], known.things)) == wrong


@pytest.mark.parametrize("sentence, wrong", [
    ("Two electrons fill the outer shell.", 1), ("Both electrons are in the outer shell, making oxygen highly reactive.", 1), ("The outer shell has 6 electrons.", 0),
    ("It needs two more electrons in the outer shell.", 0), ("The inner shell has 2 electrons and the outer shell 6.", 0),
])
def test_captions_about_the_outer_shell(sentence, wrong):
    atom("oxygen")
    assert len(find_wrong([sentence], [], known.things)) == wrong


def test_simple_sums_are_corrected_without_the_model():
    assert corrections(["40 + 56 + 14 + 58 = 178"]) == [("178", "168")]
    assert corrections([r"\frac{6}{36} = \frac{1}{6}", "x = 178", r"900 \div 300 = 3", "2 = 3", r"\frac{1}{3} = 1"]) == []
    code = 'self.show(formula("40", "+", "58", "=", "178"))\nself.say("That adds up to 178 hours, not 1178 or 178.5.")\nx = 178\n'
    assert correct_numbers(code, [("178", "168")]) == code.replace('"178"', '"168"').replace("to 178 hours", "to 168 hours")


def test_numbers_look_like_people_write_them():
    g = graph(lambda x: 5 * x, x_range=(0, 12))
    cross = g.meet(lambda x: 30)
    assert f"{cross.x:.1f} {cross.y:.2f} {cross.x}" == "6 30 6"
    assert [text_of(t) for t in pie({"Work": 40, "Sleep": 56, "Sport": 14, "Free": 58}).labels] == ["Work 24%", "Sleep 33%", "Sport 8%", "Free 35%"]


def test_a_caterpillar_is_not_a_person():
    from clawkit import icons, stick_figure
    if not icons._all():
        pytest.skip("the drawings are not installed")
    with pytest.raises(ValueError, match='icon\\("caterpillar"\\)'):
        stick_figure("caterpillar")
    assert stick_figure("Ana") and stick_figure("doctor") and stick_figure()


def test_supply_and_demand_cannot_be_swapped():
    g = graph(lambda x: 1 + x / 2, x_range=(0, 10), x_label="quantity", y_label="price", name="demand")
    g.add_curve(lambda x: 4 - x / 2, name="supply")
    assert len(set(find_wrong(["The upward sloping line is the demand curve."], [], known.things))) == 2
    known.forget()
    market()
    assert find_wrong(["Any caption."], [], known.things) == []


@pytest.mark.parametrize("sentence, wrong", [
    ("The plant grew 31 centimeters in four weeks.", True), ("The plant grew 11 cm in the last week.", True), ("The plant grew 5 cm in the last week.", False),
    ("It grew 11 cm in four weeks.", False), ("It grew by 4 cm from week 2 to week 3.", False), ("It grew from 3 to 14 cm.", False), ("It grew to 14 cm.", False),
    ("It grew 367 percent.", False), ("It grew 5 times.", False), ("The plant grew.", False),
])
def test_captions_about_growth(sentence, wrong):
    known.forget()
    bars({"Week 1": 3, "Week 2": 5, "Week 3": 9, "Week 4": 14})
    assert bool(find_wrong([sentence], [], known.things)) == wrong


def test_several_equations_in_one_formula():
    assert find_wrong([], ["3+2=5, 5+4=9, 9+5=5"], []) and not find_wrong([], ["3+2=5, 5+4=9, 9+5=14"], [])
    assert not find_wrong([], [r"a_1 = 3,\quad a_2 = 5"], []) and not find_wrong([], ["f(1, 2) = 3"], [])
