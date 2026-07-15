from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import requests
import os
import time
from functools import lru_cache

# -----------------------------
# Load Environment Variables
# -----------------------------

load_dotenv()

TMDB_API_KEY = os.getenv("TMDB_API_KEY")
TMDB_READ_TOKEN = os.getenv("TMDB_READ_TOKEN")

print("TMDB API KEY LOADED:", TMDB_API_KEY)
print("TMDB TOKEN LOADED:", bool(TMDB_READ_TOKEN))


if not TMDB_API_KEY:
    raise Exception("TMDB_API_KEY not found in .env file")

BASE_URL = "https://api.themoviedb.org/3"
IMAGE_BASE = "https://image.tmdb.org/t/p/w500"

app = Flask(__name__)

# -----------------------------
# Requests Session
# -----------------------------

session = requests.Session()

session.headers.update({
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json"
})


# -----------------------------
# TMDB Request Helper
# -----------------------------

def tmdb_get(endpoint, params=None):

    if params is None:
        params = {}

    url = BASE_URL + endpoint

    for attempt in range(5):

        try:

            params["api_key"] = TMDB_API_KEY

            response = session.get(
    url,
    params=params,
    timeout=30
)

            response.raise_for_status()

            return response.json()

        except requests.exceptions.RequestException as e:

            print(f"TMDB ERROR ({attempt+1}/5):", e)
            time.sleep(2)

    return {}
# -----------------------------
# Genre Loader
# -----------------------------

GENRES = {}

def load_genres():

    global GENRES

    data = tmdb_get("/genre/movie/list")

    if "genres" in data:

        GENRES = {
            g["id"]: g["name"]
            for g in data["genres"]
        }

        print("Genres loaded:", len(GENRES))

load_genres()

# -----------------------------
# Format Movie
# -----------------------------

def format_movie(movie):

    poster = ""

    if movie.get("poster_path"):
        poster = IMAGE_BASE + movie["poster_path"]

    genres = []

    if "genre_ids" in movie:

        for gid in movie["genre_ids"]:

            if gid in GENRES:
                genres.append(GENRES[gid])

    elif "genres" in movie:

        genres = [
            g["name"]
            for g in movie["genres"]
        ]

    return {

        "id": movie.get("id"),

        "title": movie.get("title", "Unknown"),

        "poster": poster,

        "rating": round(
            movie.get("vote_average", 0),
            1
        ),

        "year": movie.get(
            "release_date",
            ""
        )[:4],

        "language": movie.get(
            "original_language",
            ""
        ).upper(),

        "overview": movie.get(
            "overview",
            ""
        ),

        "genres": genres

    }

# -----------------------------
# Search Movies
# -----------------------------

def search_movies(query):

    query = query.strip()

    if not query:
        return []

    data = tmdb_get(

        "/search/movie",

        {
            "query": query,
            "include_adult": False,
            "language": "en-US"
        }

    )

    return data.get("results", [])

# -----------------------------
# Movie Details
# -----------------------------

@lru_cache(maxsize=500)
def get_movie_details(movie_id):

    return tmdb_get(

        f"/movie/{movie_id}",

        {
            "append_to_response": "videos,credits",
            "language": "en-US"
        }

    )

# -----------------------------
# Similar Movies
# -----------------------------

def get_recommendations(movie_id):

    data = tmdb_get(

        f"/movie/{movie_id}/recommendations"

    )

    return data.get("results", [])
# -----------------------------
# Trending Movies
# -----------------------------

def get_trending():

    data = tmdb_get(
        "/trending/movie/week"
    )

    return data.get("results", [])[:12]


# -----------------------------
# Top Rated Movies
# -----------------------------

def get_top_rated():

    data = tmdb_get(
        "/movie/top_rated"
    )

    return data.get("results", [])[:12]


# -----------------------------
# Upcoming Movies
# -----------------------------

def get_upcoming():

    data = tmdb_get(
        "/movie/upcoming"
    )

    return data.get("results", [])[:12]


# -----------------------------
# Actor Details
# -----------------------------

@lru_cache(maxsize=300)
def get_actor_details(actor_id):

    return tmdb_get(

        f"/person/{actor_id}",

        {
            "append_to_response": "combined_credits",
            "language": "en-US"
        }

    )
def get_watch_providers(movie_id):

    try:

        url = f"{BASE_URL}/movie/{movie_id}/watch/providers"

        response = requests.get(
            url,
            params={
                "api_key": TMDB_API_KEY
            },
            timeout=20
        )

        response.raise_for_status()

        data = response.json()


        results = data.get(
            "results",
            {}
        )


        print("COUNTRIES AVAILABLE:")
        print(results.keys())


        country = (
            results.get("IN")
            or
            results.get("US")
            or
            {}
        )


        return {

            "link": country.get(
                "link"
            ),

            "flatrate": country.get(
                "flatrate",
                []
            ),

            "rent": country.get(
                "rent",
                []
            ),

            "buy": country.get(
                "buy",
                []
            )

        }


    except Exception as e:

        print(
            "WATCH PROVIDER ERROR:",
            e
        )

        return {

            "link": None,

            "flatrate": [],

            "rent": [],

            "buy": []

        }
# -----------------------------
# Home Page
# -----------------------------

# -----------------------------
# Home Page
# -----------------------------

@app.route("/")
def home():

    trending_movies = get_trending()

    trending = [
        format_movie(movie)
        for movie in trending_movies
    ]

    top_rated = [
        format_movie(movie)
        for movie in get_top_rated()
    ]

    upcoming = [
        format_movie(movie)
        for movie in get_upcoming()
    ]

    hero = {}

    if trending_movies:

        hero_movie = trending_movies[0]

        hero = {

            "id": hero_movie.get("id"),

            "title": hero_movie.get("title"),

            "rating": round(
                hero_movie.get("vote_average", 0),
                1
            ),

            "language": hero_movie.get(
                "original_language",
                ""
            ).upper(),

            "overview": hero_movie.get(
                "overview",
                ""
            ),

            "backdrop":
            "https://image.tmdb.org/t/p/original"
            +
            hero_movie.get("backdrop_path", "")

        }


    return render_template(

        "index.html",

        trending=trending,

        top_rated=top_rated,

        upcoming=upcoming,

        hero=hero

    )
# -----------------------------
# Search Page
# -----------------------------

@app.route("/search")
def search():

    query = request.args.get("query", "").strip()

    if not query:
        query = request.args.get("q", "").strip()

    if not query:

        return render_template(
            "search.html",
            query="",
            movies=[]
        )

    results = search_movies(query)

    movies = [
        format_movie(movie)
        for movie in results
    ]

    return render_template(
        "search.html",
        query=query,
        movies=movies
    )
# -----------------------------
# Movie Details Page
# -----------------------------

# -----------------------------
# Movie Details Page
# -----------------------------

# -----------------------------
# Movie Details Page
# -----------------------------

@app.route("/movie/<int:movie_id>")
def movie(movie_id):

    details = get_movie_details(movie_id)
    

    if not details:
     return "Movie not found."

    providers = get_watch_providers(movie_id)

    print("WATCH PROVIDERS")
    print(providers)

    streaming = providers.get("flatrate", [])
    rent = providers.get("rent", [])
    buy = providers.get("buy", [])


    # Poster

    poster = ""

    if details.get("poster_path"):

        poster = IMAGE_BASE + details["poster_path"]



    # Similar Movies

    recommendations = [

        format_movie(movie)

        for movie in get_recommendations(movie_id)

    ]



    # Cast

    cast = details.get(
        "credits",
        {}
    ).get(
        "cast",
        []
    )[:8]
        # Crew

    crew = details.get("credits", {}).get("crew", [])

    director = ""

    writers = []

    for person in crew:

        if person.get("job") == "Director":
            director = person.get("name")

        if person.get("job") in [
            "Writer",
            "Screenplay",
            "Story"
        ]:
            writers.append(person.get("name"))

    # Remove duplicate writer names
    writers = list(dict.fromkeys(writers))
 



    # Trailer

    trailer = ""

    videos = details.get(
        "videos",
        {}
    ).get(
        "results",
        []
    )


    print("Movie ID:", movie_id)
    print("Videos:", videos)



    # Official Trailer

    for video in videos:

        if (
            video.get("site") == "YouTube"
            and video.get("type") == "Trailer"
            and video.get("official") == True
        ):

            trailer = (
                "https://www.youtube.com/embed/"
                + video["key"]
                + "?rel=0"
            )

            break



    # Any Trailer fallback

    if not trailer:

        for video in videos:

            if (
                video.get("site") == "YouTube"
                and video.get("type") == "Trailer"
            ):

                trailer = (
                    "https://www.youtube.com/embed/"
                    + video["key"]
                    + "?rel=0"
                )

                break



    print("Trailer =", trailer)



    return render_template(

        "movie.html",

        movie=details,

        poster=poster,

        trailer=trailer,

        recommendations=recommendations,

        cast=cast,
        director=director,
        writers=writers,
        streaming=streaming,
        rent=rent,
        buy=buy,
        providers=providers

    )
# -----------------------------
# Actor Profile Page
# -----------------------------

@app.route("/actor/<int:actor_id>")
def actor(actor_id):

    details = get_actor_details(actor_id)

    if not details:
        return "Actor not found."

    profile = ""

    if details.get("profile_path"):
        profile = IMAGE_BASE + details["profile_path"]

    movies = []

    credits = details.get(
        "combined_credits",
        {}
    ).get(
        "cast",
        []
    )

    # Sort by popularity
    credits = sorted(
        credits,
        key=lambda x: x.get("popularity", 0),
        reverse=True
    )

    for movie in credits:

        if movie.get("poster_path") and movie.get("title"):

            movies.append(format_movie(movie))

        if len(movies) == 12:
            break

    return render_template(
        "actor.html",
        actor=details,
        profile=profile,
        movies=movies
    )


# -----------------------------
# Live Search API
# -----------------------------

@app.route("/api/search")
def api_search():

    query = request.args.get("q", "").strip()

    if len(query) < 2:
        return jsonify([])

    results = search_movies(query)

    movies = []

    for movie in results[:8]:

        movies.append({

            "id": movie.get("id"),

            "title": movie.get("title", "")

        })

    return jsonify(movies)


# -----------------------------
# Run App
# -----------------------------

if __name__ == "__main__":

    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port
    )