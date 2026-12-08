"""Flask API 與網頁入口。"""
import os
from flask import Flask, jsonify, render_template, request
from game.engine import Game, GameError

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
# V1.0 使用記憶體遊戲房間；Render 單一執行個體可供本機/展示使用。
games = {}


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/new")
def new_game():
    data = request.get_json(silent=True) or {}
    try:
        count = int(data.get("player_count", 3))
        game = Game.new(count, names=data.get("names"), seed=data.get("seed"))
        games[game.game_id] = game
        return jsonify({"ok": True, "game": game.to_dict()}), 201
    except (ValueError, TypeError, GameError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.get("/api/state/<game_id>")
def state(game_id):
    game = games.get(game_id)
    if not game:
        return jsonify({"ok": False, "error": "找不到這場遊戲，請重新開始。"}), 404
    return jsonify({"ok": True, "game": game.to_dict()})


@app.post("/api/action/<game_id>")
def action(game_id):
    game = games.get(game_id)
    if not game:
        return jsonify({"ok": False, "error": "找不到這場遊戲，請重新開始。"}), 404
    data = request.get_json(silent=True) or {}
    try:
        result = game.act(data.get("action"), data)
        return jsonify({"ok": True, "result": result, "game": game.to_dict()})
    except GameError as exc:
        return jsonify({"ok": False, "error": str(exc), "game": game.to_dict()}), 400


@app.get("/api/health")
def health():
    return jsonify({"ok": True, "service": "element-boom-v1", "version": "1.0.0"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
