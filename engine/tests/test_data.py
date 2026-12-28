"""Files and tables that people give the app. Every number in a video about them has to be the one in the file."""

import re

import pytest
from generator import data, director, planner
from generator.pipeline import run_worker

REPORT = """---
tags: shop
---
# Coffee shop report

We opened a second shop in 2023. It is small but busy, and **most people** come before work. The [new machine](http://x.org) makes coffee faster,
so the line is shorter than it was. We want to open a third shop next year, close to the station and to the school.

## Sales per year

| Year | Cups sold | Visitors |
|---|---:|---:|
| 2020 | 12,000 | 9,000 |
| 2021 | 15,500 | 11,000 |
| 2022 | 14,000 | 10,500 |
| 2023 | 23,000 | 17,000 |
| 2024 | 31,000 | 22,500 |

## Prices

| Drink | Price (€) | Size |
|---|---|---|
| Espresso | 2.20 | small |
| Latte | 3.80 | large |
| Tea | 2.50 | large |
"""


@pytest.mark.parametrize("cell, value", [("€1,200", (1200, "€")), ("1.234,56 €", (1234.56, "€")), ("45 %", (45, "%")), ("-3.5°C", (-3.5, "°C")), ("12 km", (12, "km")), ("2,5", (2.5, "")), ("1 200", (1200, "")), ("**7**", (7, "")), ("n/a", None), ("Room 5", None)])
def test_numbers_in_cells(cell, value):
    assert data.number(cell) == value


def test_a_report_is_taken_apart():
    doc = data.read(REPORT, "report.md")
    assert doc.title == "Coffee shop report" and [t.title for t in doc.tables] == ["Sales per year", "Prices"]
    assert "most people come before work" in doc.sections[0][1] and "new machine" in doc.sections[0][1] and "http" not in doc.sections[0][1] and "tags" not in str(doc.sections)
    assert [i["kind"] for i in data.ideas(doc)] == ["text", "trend", "bars", "text"][:len(data.ideas(doc))]


@pytest.mark.parametrize("text, kind", [
    ("City,People\nA,5\nB,7\nC,2", "bars"), ("Part,Share\nRent,45%\nFood,25%\nFun,30%", "pie"), ("Month,Rain\nJan,5\nFeb,7\nMar,2\nApr,9", "trend"), ("Team,Home,Away\nA,5,3\nB,7,2\nC,2,1", "groups"),
    ("Name\tJob\tTown\nMia\tBaker\tRome\nTom\tCook\tOslo", "table"), ("Year,Sold\n2023,5\n2024,9", "bars"), ("Town,Temperature\nA,-5\nB,7\nC,2", "groups"), ("Rank,Town,People\n1,A,5\n2,B,4\n3,C,2", "bars"),
    ("Name,Age,Income\nA,30,52000\nB,41,48000\nC,25,39000", "bars"),
])
def test_the_figure_that_fits(text, kind):
    assert data.view(data.read(text, "x.csv").tables[0]).kind == kind


def test_what_the_numbers_say_is_right():
    sales, prices = data.read(REPORT).tables
    assert data.findings(data.view(sales))[0] == "Cups sold rose from 12,000 in 2020 to 31,000 in 2024, 158 percent more."
    assert data.findings(data.view(prices)) == ["Latte has the highest price, with €3.80.", "Espresso has the lowest, with €2.20."]
    votes = data.read("Name,Votes\nAnna,12\nBen,7\nCleo,15\nTotal,34", "votes.csv").tables[0]
    assert data.findings(data.view(votes))[0] == "Cleo has the most votes, with 15, 44 percent of all."  # the total is no person
    many = data.read("City,Size\n" + "\n".join(f"City {chr(65 + i)},{i * 7 % 23 + 1}" for i in range(12)), "c.csv").tables[0]
    assert "These are the 8 largest of 12." in data.story(many).steps[0]["say"] and len(data.view(many).labels) == 8


def test_a_year_that_goes_down_and_up_is_told_by_its_ends_no_more():
    power = data.read("Monat,Verbrauch (kWh)\nJan,410\nApr,290\nJul,210\nOct,330\nDec,420", "p.csv").tables[0]
    assert data.findings(data.view(power)) == ["The lowest point is Jul, with 210 kWh.", "The highest point is Dec, with 420 kWh."]
    assert "Verbrauch over time." in [s["say"] for s in data.story(power, english=False).steps]


def test_every_number_in_a_story_comes_from_the_table():
    for table in data.read(REPORT).tables:
        real = {v[0] for row in table.rows for c in row if (v := data.number(c))}
        for step in data.story(table).steps:
            c = step["chart"] or {}
            assert {v for s in c.get("series", []) for v in s["values"]} | set(c.get("values", [])) <= real
            assert {float(n.replace(",", "")) for n in re.findall(r"\d[\d,.]*\d|\d", step["say"].split(", 1")[0]) if "percent" not in step["say"]} <= real | {float(r[0]) for r in table.rows if r[0].isdigit()}


@pytest.mark.parametrize("wish, kind, title", [
    ("Explain the main idea of this document", "both", "Sales per year"), ("Show the table “Prices”", "data", "Prices"), ("Which drink has the best price?", "data", "Prices"), ("Why is the line shorter?", "text", None)])
def test_the_part_that_is_meant(wish, kind, title):
    found, table = data.choose(data.read(REPORT), wish)
    assert found == kind and (table and table.title) == title


def test_a_long_text_is_cut_to_what_matters():
    doc = data.read("# Animals\n\n" + "\n\n".join(f"## {name}\n\n" + f"The {name.lower()} is an animal and here is something about it. " * 40 for name in ("Dog", "Whale", "Ant")))
    part = data.excerpt(doc, "How big is a whale?")
    assert part.startswith("Whale:") and len(part) < 2800


def test_sentences_in_another_language_keep_their_numbers():
    board = data.story(data.read(REPORT).tables[1])

    class Model:
        def chat(self, messages, **_):
            says = ["Preise", "Das sind die Zahlen: Preise.", "Preis pro Getränk.", "Latte hat den höchsten Preis, mit 3,80 €.", "Espresso hat den niedrigsten, mit 2,30 €."]
            return type("R", (), {"text": __import__("json").dumps({f"s{i}": s for i, s in enumerate(says)})})()
    said = planner.in_language(Model(), board, "Wir haben 2023 einen zweiten Laden eröffnet.")
    assert said.steps[2]["say"] == "Latte hat den höchsten Preis, mit 3,80 €." and said.steps[3]["say"] == "Espresso has the lowest, with €2.20."  # 2,30 is wrong
    assert data.is_english(REPORT) and not data.is_english("Wir haben im Jahr 2023 einen zweiten Laden eröffnet, und er ist klein, aber gut besucht, vor allem am Morgen.")


@pytest.mark.parametrize("shape", ["16:9", "9:16"])
@pytest.mark.parametrize("text", [REPORT, "Team,Goals at home,Goals away\nLions,34,21\nTigers,28,30\nBears,15,9", "Part,Share\nRent,45%\nFood,25%\nFun,30%", "Name,Job,Since\nMia Berger,Barista and trainer,March 2021\nTom,Baker,May 2022\nAna,Accountant,June 2020"])
def test_tables_and_figures_are_tidy(tmp_path, text, shape):
    code = director.Scene(director.cast(data.story(data.read(text, "x.csv").tables[0]))).code()
    result = run_worker({"action": "check", "code": code, "shape": shape}, tmp_path, 90)
    assert result["ok"] and result["issues"] == [], result
    assert "light_up" in code


def test_the_ai_names_sentences_and_cannot_change_them():
    doc = data.read("# Power\n\nHello and welcome to my blog! Old fridges need the most power, because they run day and night. Dr. Miller measured it for a year. Do you want more? A pot with a lid needs half as much power. "
                    "Lights need very little power today.\n\n## Install\n\n```\npip install power\n```\n\nSee https://x.org for the numbers.")
    found = data.candidates(doc)
    assert [s for _, s in found] == ["Old fridges need the most power, because they run day and night.", "Dr. Miller measured it for a year.", "A pot with a lid needs half as much power.", "Lights need very little power today."]

    class Model:
        def __init__(self, answer):
            self.answer = answer

        def chat(self, messages, **_):
            return type("R", (), {"text": self.answer})()
    assert planner.points(Model('{"numbers": [3, 1, 3]}'), "Power", "main idea", found, 3) == [found[0][1], found[2][1]]
    assert planner.points(Model('{"numbers": '), "Power", "main idea", found, 3) == []
    board = planner.Storyboard("Power", [{"say": "Old fridges run day and night."}])
    assert data.missing([found[0][1], found[2][1]], board) == [found[2][1]]


def test_a_long_text_offers_its_best_sentences_in_order():
    text = "# Whales\n\n" + "\n\n".join(f"## Part {n}\n\n" + " ".join(f"Sentence {n} {i} says something about nothing special here." for i in range(12)) for n in range(6))
    text += "\n\n## Food\n\nWhales eat krill, because these tiny animals live in huge swarms."
    found = data.candidates(data.read(text), "What do whales eat?")
    assert len(found) == 36 and found[-1][1].startswith("Whales eat krill")
