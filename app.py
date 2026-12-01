"""Run with: streamlit run app.py"""
from pathlib import Path
import pandas as pd
import streamlit as st
from movie_finder import load_catalog


ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Movie Finder", page_icon="🎬", layout="wide")
st.markdown("""<style>
.block-container {max-width:1180px; padding-top:2.4rem; padding-bottom:3rem;}
h1 {letter-spacing:-.055em; font-weight:800 !important;}
h2,h3 {letter-spacing:-.025em;}
[data-testid="stMetric"] {background:rgba(168,135,210,.08); border:1px solid rgba(168,135,210,.18);
border-radius:12px; padding:16px;}
[data-testid="stSidebar"] {border-right:1px solid rgba(168,135,210,.18);}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def get_data():
    return load_catalog(ROOT / "data")


try:
    catalog, report = get_data()
except (ValueError, OSError) as error:
    st.error(f"Could not load the data: {error}")
    st.stop()


def table(movies):
    return pd.DataFrame([{
        "ID": m.movie_id, "Movie": m.title,
        "Genres": " · ".join(m.genres) or "Unspecified",
        "Average ★": float(m.average_rating) if m.average_rating is not None else None,
        "Ratings": m.rating_count,
        "Max runtime (min)": float(catalog.runtime(m.movie_id).max_minutes) if catalog.runtime(m.movie_id) else None,
    } for m in movies], columns=["ID", "Movie", "Genres", "Average ★", "Ratings", "Max runtime (min)"])


def show_table(movies):
    st.dataframe(table(movies), hide_index=True, width="stretch",
                 column_config={"Average ★": st.column_config.NumberColumn(format="%.3f")})


with st.sidebar:
    st.markdown("### 🎬 Movie Finder")
    st.caption("A small collection. A clearer choice.")
    st.divider()
    st.markdown("**What would you like to watch?**")
    st.write("Find a title, explore a genre, or compare a few possibilities.")
    st.divider()
    st.markdown("**About this collection**")
    st.caption("MovieLens small · September 2018 snapshot. These are historical community ratings, not current releases or streaming availability.")
    st.link_button("Dataset & credits ↗", "https://grouplens.org/datasets/movielens/latest/")
    st.caption(f"Wikidata running times: {catalog.runtime_summary()['usable_runtimes']:,} films. Multiple listed editions use the longest runtime.")
    with st.expander("Data checks"):
        st.json(report.as_dict())

st.caption("THE MOVIELENS COLLECTION")
st.title("Your next movie, with context.")
st.write("A high score tells one story. How many people rated it tells another.")
stats = catalog.summary()
cols = st.columns(3)
cols[0].metric("Movies to explore", f"{stats['movies']:,}")
cols[1].metric("Community ratings", f"{stats['ratings']:,}")
cols[2].metric("Genres", stats["genres"])
st.write("")
search_tab, ranking_tab, compare_tab = st.tabs(["Search & details", "Top movies", "Compare"])

with search_tab:
    st.subheader("Start with a title")
    query = st.text_input("Search titles", placeholder="Try Toy Story, Matrix, or Amélie")
    if query.strip():
        matches = catalog.search(query)
        st.caption(f"{len(matches):,} matches · Title substring, ignoring case")
        if matches:
            show_table(matches[:100])
            if len(matches) > 100:
                st.caption("Showing the first 100 by movie ID. Narrow your search to see other matches.")
            selected = st.selectbox("Open a movie", [m.movie_id for m in matches],
                                    format_func=lambda i: f"{catalog.get(i).title} · #{i}")
            movie = catalog.get(selected)
            with st.container(border=True):
                st.markdown(f"### {movie.title}")
                st.caption(" · ".join(movie.genres) or "No genres listed")
                left, right = st.columns(2)
                left.metric("Average rating", f"{float(movie.average_rating):.3f} / 5" if movie.rating_count else "Not rated")
                right.metric("Rating count", movie.rating_count)
                runtime = catalog.runtime(selected)
                if runtime:
                    variants = ", ".join(f"{float(v):g}" for v in runtime.variants_minutes)
                    st.write(f"Listed running time(s): {variants} minutes. Time filters use the longest.")
                    st.link_button("Running-time source ↗", runtime.source_url)
                else:
                    st.caption("Running time is unavailable in this collection; no estimate is substituted.")
                st.caption("Use the ID in the Compare tab to add this movie to a shortlist.")
        else:
            st.info("No matching titles. Try a shorter part of the name.")
    else:
        st.info("Search the collection by title. You can also start with the Top movies tab.")

with ranking_tab:
    st.subheader("Find the best-rated movies in a genre")
    a, b, c = st.columns([2, 1, 1])
    genre = a.selectbox("Genre", ["All genres", *catalog.genres])
    minimum = b.number_input("Minimum ratings", min_value=1, max_value=1000, value=20, step=1)
    k = c.selectbox("Show top", [5, 10, 20, 50])
    limit_runtime = st.toggle("Fit my available time", value=False)
    time_budget = st.number_input("Time available (minutes)", min_value=1, max_value=600, value=120,
                                  disabled=not limit_runtime)
    chosen_genre = None if genre == "All genres" else genre
    results = catalog.top_movies(chosen_genre, int(minimum), k,
                                  max_minutes=int(time_budget) if limit_runtime else None)
    if limit_runtime:
        st.caption("Only known running times are included. The longest listed edition must fit your time. Runtime coverage is limited to films with at least 20 MovieLens ratings in the captured snapshot.")
    st.caption("Average rating: highest first · Ties: smaller movie ID first · Minimum includes the boundary")
    if results:
        show_table(results)
        st.download_button("Save this shortlist as CSV", table(results).to_csv(index=False).encode("utf-8"),
                           file_name="movie_shortlist.csv", mime="text/csv")
    else:
        st.info("No movies meet this threshold. Lower the minimum or choose another genre.")
    with st.expander("Why does the minimum matter?"):
        st.write("A movie with one five-star rating can outrank a movie with hundreds of four-star ratings. The minimum lets you choose how much rating support to require. It is a filter, not a confidence interval or a personalized prediction.")
        for threshold in (1, 20, 100):
            first = catalog.top_movies(chosen_genre, threshold, 1)
            if first:
                m = first[0]
                st.write(f"Minimum {threshold}: {m.title} — {float(m.average_rating):.3f} ★ from {m.rating_count} ratings")

with compare_tab:
    st.subheader("Put a few choices side by side")
    st.caption("Search by title or movie ID. Choose 2–5 movies; order follows your selections.")
    choices = sorted(catalog.movies, key=lambda m: m.title.casefold())
    ids = st.multiselect("Choose movies to compare", [m.movie_id for m in choices],
                         default=[1, 260], max_selections=5,
                         format_func=lambda i: f"{catalog.get(i).title} · #{i}")
    if len(ids) >= 2:
        selected_movies = catalog.compare(ids)
        show_table(selected_movies)
        st.caption("Average ratings use the left axis; rating counts are listed separately above.")
        chart = pd.DataFrame({"Movie": [m.title for m in selected_movies],
                              "Average ★": [float(m.average_rating) if m.rating_count else None for m in selected_movies]}).set_index("Movie")
        st.bar_chart(chart, color="#A78BFA", horizontal=True)
    else:
        st.info("Select at least two movies to compare.")

st.divider()
st.caption("Built for SI 507 · MovieLens by GroupLens Research · Running times from Wikidata (CC0) · Scores describe this sample.")
