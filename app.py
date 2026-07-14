from flask import Flask, render_template, request
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)

# Load movie dataset
movies = pd.read_csv("movies.csv")

# Combine genre and description for recommendation
movies["features"] = movies["genre"] + " " + movies["description"]

# Convert text into vectors
vectorizer = TfidfVectorizer()

feature_matrix = vectorizer.fit_transform(movies["features"])

# Calculate similarity
similarity = cosine_similarity(feature_matrix)


def recommend(movie_name):
    movie_index = movies[movies["title"] == movie_name].index[0]

    similarity_scores = list(
        enumerate(similarity[movie_index])
    )

    sorted_movies = sorted(
        similarity_scores,
        key=lambda x: x[1],
        reverse=True
    )

    recommendations = []

    for i in sorted_movies[1:4]:
        recommendations.append(
            movies.iloc[i[0]]["title"]
        )

    return recommendations


@app.route("/", methods=["GET", "POST"])
def home():

    recommendations = []

    movie_list = movies["title"].values

    if request.method == "POST":
        selected_movie = request.form["movie"]
        recommendations = recommend(selected_movie)

    return render_template(
        "index.html",
        movies=movie_list,
        recommendations=recommendations
    )


if __name__ == "__main__":
    app.run(debug=True)