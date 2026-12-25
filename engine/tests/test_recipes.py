"""Recipes teach the model, so each must be flawless in every common video shape."""

import json

import pytest
from generator import recipes
from generator.pipeline import ROOT, load_messages, run_worker

ALL = recipes.all_recipes()


@pytest.mark.parametrize("shape", ["16:9", "9:16", "1:1"])
@pytest.mark.parametrize("recipe", ALL, ids=lambda r: r.name)
def test_recipe_is_flawless(recipe, shape, tmp_path):
    result = run_worker({"action": "check", "code": recipe.code, "shape": shape}, tmp_path, 60)
    assert result["ok"], result["error"]
    assert result["issues"] == []


def test_similar_prompts_find_the_right_recipe():
    for prompt, name in {
        "Show how a sine wave is made from a point moving around a circle.": "wave_from_circle",
        "What is a derivative?": "tangent_slides", "Solve 2x + 3 = 11 step by step.": "solve_step_by_step",
        "What is a water molecule made of?": "molecule", "Compare cats and dogs as pets": "two_side_by_side",
        "A timeline of my company: 2020 idea, 2021 launch": "events_in_order",
    }.items():
        assert recipes.closest(prompt)[0].name == name


def test_unknown_topics_get_drawings_that_move():
    names = [r.name for r in recipes.closest("haiku poetry")]
    assert names == [recipes.STORY, recipes.GENERAL]
    assert all("icon" in r.code for r in recipes.closest("How does a caterpillar become a butterfly?"))


def test_copies_are_noticed():
    doubling = load_messages("kit", "16:9")[2]["content"]
    assert recipes.is_copy(doubling, [doubling], "Explain the Pythagorean theorem")
    assert not recipes.is_copy(doubling, [doubling], "Show the power of doubling")
    assert not recipes.is_copy('self.title("Other")\nself.say("new")', [doubling], "Other")


def test_recipes_do_not_answer_the_unseen_test_prompts():
    """The second half of the benchmark must stay a fair test of topics without a recipe."""
    prompts = json.loads((ROOT / "bench/prompts.json").read_text("utf-8"))["prompts"]
    questions = {r.question.lower() for r in ALL}
    assert not questions & {p["prompt"].lower() for p in prompts}


def test_weak_matches_are_not_shown():
    names = [r.name for r in recipes.closest("Explain photosynthesis simply.")]
    assert names == ["in_and_out", recipes.GENERAL]
    assert [r.name for r in recipes.closest("Plant a tree in the garden")][0] == recipes.GENERAL


def test_people_come_with_their_topic():
    names = [r.name for r in recipes.closest("me explaining how the Moon moves around the Earth", people=True)]
    assert names == ["orbit", "person_explains"]
    assert "stick_figure" in recipes.closest("haiku", people=True)[-1].code


def test_notices_a_scene_about_something_else():
    scene = '# 1. Show a stick figure\n# 2. Move it\nself.title("Moving figure")\nself.say("Here is Tom.")'
    assert not recipes.is_about(scene, "me waving and explaining why the Moon changes its shape")
    assert recipes.is_about('self.title("Phases of the Moon")', "me waving and explaining why the Moon changes its shape")
    assert recipes.is_about("self.play(wave(me))", "me waving hello to everyone")
    assert recipes.is_about(scene, "চাঁদের আকার কেন বদলায়")  # other alphabets cannot be compared


@pytest.mark.parametrize("prompt", json.loads((ROOT / "bench/prompts.json").read_text("utf-8"))["prompts"], ids=lambda p: p["id"])
def test_real_scenes_are_recognised(prompt):
    scenes = [f.read_text("utf-8") for f in (ROOT / "bench/runs").glob(f"consistency*/*/kit/{prompt['id']}/*/scene.py")]
    if not scenes:
        pytest.skip("no finished run on this computer")
    assert all(recipes.is_about(scene, prompt["prompt"]) for scene in scenes)
