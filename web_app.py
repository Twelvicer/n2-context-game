import json
import uuid
from flask import Flask, jsonify, request, render_template
from game_play import ContextoGame, vocab_list, model, calculate_similarity


app = Flask(__name__)


MAX_ATTEMPTS = 20
games = {}


def create_game():
    game = ContextoGame(vocab_list, model)
    game_id = str(uuid.uuid4())
    games[game_id] = {"game": game, "attempts": 0}
    return game_id, game


def find_vocab_item(word):
    return next(
        (
            item
            for item in vocab_list
            if item["word"] == word or item["kana"] == word
        ),
        None,
    )


def get_word_vector(game, word):
    return game.get_word_vector(word)


def similarity_to_color(similarity):
    if similarity < 0.3:
        return "#e74c3c"
    if similarity < 0.7:
        return "#f1c40f"
    return "#2ecc71"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/new-game", methods=["POST"])
def new_game():
    game_id, game = create_game()
    return jsonify(
        {
            "gameId": game_id,
            "pos": game.target.get("pos", ""),
            "maxAttempts": MAX_ATTEMPTS,
            "remainingAttempts": MAX_ATTEMPTS,
        }
    )


@app.route("/api/guess", methods=["POST"])
def guess():
    data = request.get_json(silent=True) or {}
    game_id = data.get("gameId")
    guess_word = (data.get("guess") or "").strip()

    if not game_id or game_id not in games:
        return jsonify(
            {
                "error": "無効なゲームIDです。ページを再読み込みしてください。",
            }
        ), 400

    if not guess_word:
        return jsonify(
            {
                "error": "推測する単語を入力してください。",
            }
        ), 400

    state = games[game_id]
    game = state["game"]
    attempts = state["attempts"]

    if attempts >= MAX_ATTEMPTS:
        return jsonify(
            {
                "error": "このゲームはすでに終了しています。新しいゲームを始めてください。",
                "isGameOver": True,
                "remainingAttempts": 0,
                "maxAttempts": MAX_ATTEMPTS,
                "targetWord": game.target["word"],
                "targetKana": game.target["kana"],
                "pos": game.target.get("pos", ""),
            }
        ), 400

    attempts += 1
    state["attempts"] = attempts
    remaining = max(0, MAX_ATTEMPTS - attempts)

    vocab_item = find_vocab_item(guess_word)
    if not vocab_item:
        payload = {
            "error": "この単語はN2語彙リストに含まれていません。",
            "remainingAttempts": remaining,
            "maxAttempts": MAX_ATTEMPTS,
        }
        if remaining <= 0:
            payload.update(
                {
                    "isGameOver": True,
                    "targetWord": game.target["word"],
                    "targetKana": game.target["kana"],
                    "pos": game.target.get("pos", ""),
                }
            )
        return jsonify(payload), 400

    guess_vec = get_word_vector(game, guess_word)
    if guess_vec is None:
        payload = {
            "error": "この単語にはベクトルがありません。別の単語を試してください。",
            "remainingAttempts": remaining,
            "maxAttempts": MAX_ATTEMPTS,
        }
        if remaining <= 0:
            payload.update(
                {
                    "isGameOver": True,
                    "targetWord": game.target["word"],
                    "targetKana": game.target["kana"],
                    "pos": game.target.get("pos", ""),
                }
            )
        return jsonify(payload), 400

    similarity = float(calculate_similarity(game.target_vec, guess_vec))
    color = similarity_to_color(similarity)

    is_correct = vocab_item["kana"] == game.target["kana"]

    response = {
        "similarity": similarity,
        "similarityPercent": f"{similarity * 100:.2f}",
        "color": color,
        "isCorrect": is_correct,
        "targetWord": game.target["word"],
        "targetKana": game.target["kana"],
        "pos": game.target.get("pos", ""),
        "remainingAttempts": remaining,
        "maxAttempts": MAX_ATTEMPTS,
    }

    if not is_correct and remaining <= 0:
        response["isGameOver"] = True

    return jsonify(response)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
