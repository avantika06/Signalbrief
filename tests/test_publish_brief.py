from app.tools.publish_brief import _slugify


def test_slugify_normalizes_title() -> None:
    assert _slugify("Eco SUV Launch Brief!") == "eco-suv-launch-brief"

