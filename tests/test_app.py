"""Exercise real Streamlit interactions, including empty and filtered results."""
from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_streamlit_interactions():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    assert not app.exception
    app.toggle[0].set_value(True).run()
    app.number_input[1].set_value(90).run()
    ranked = app.dataframe[0].value
    assert not ranked.empty
    assert ranked["Max runtime (min)"].notna().all()
    assert (ranked["Max runtime (min)"] <= 90).all()
    impact = next(frame.value for frame in app.dataframe
                  if "Minimum ratings" in frame.value.columns)
    from movie_finder import load_catalog
    catalog, _ = load_catalog(Path(__file__).resolve().parents[1] / "data")
    expected = catalog.threshold_comparison(max_minutes=90)
    assert impact["First-ranked movie"].tolist() == [row["leader_title"] for row in expected]
    assert impact["Eligible movies"].tolist() == [row["eligible_movies"] for row in expected]
    app.toggle[0].set_value(False).run()
    assert len(app.tabs) == 3
    assert app.metric[0].value == "9,742"
    app.text_input[0].set_value("Toy Story").run()
    assert not app.exception
    assert "Toy Story" in app.dataframe[0].value.iloc[0]["Movie"]
    app.selectbox[1].select("Drama").run()
    app.number_input[0].set_value(1000).run()
    assert not app.exception
    assert any("No movies meet" in message.value for message in app.info)
    app.multiselect[0].set_value([1]).run()
    assert any("Select at least two" in message.value for message in app.info)
    app.text_input[0].set_value("zzzz_no_such_movie").run()
    assert any("No matching titles" in message.value for message in app.info)
    assert not app.exception
