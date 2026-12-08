"""元素碰碰樂 V1.0 遊戲規則引擎。"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass, field
import random
import uuid

ELEMENTS = ["火", "水", "風", "土"]
BOMB = "碰碰炸彈"
CARD_COUNTS = {element: 9 for element in ELEMENTS} | {BOMB: 4}


class GameError(Exception):
    """可預期的玩家操作或遊戲狀態錯誤。"""


@dataclass
class Player:
    name: str
    hand: list[str] = field(default_factory=list)


class Game:
    """單機輪流制遊戲；炸彈拍桌由第一個送達的玩家操作代表。"""

    def __init__(self, player_count: int, names=None, seed=None):
        self.game_id = uuid.uuid4().hex[:12]
        self.rng = random.Random(seed)
        self.players = [
            Player((str(names[i]).strip() if names and i < len(names) and str(names[i]).strip() else f"玩家 {i + 1}"))
            for i in range(player_count)
        ]
        self.deck = [card for card, count in CARD_COUNTS.items() for _ in range(count)]
        self.rng.shuffle(self.deck)
        self.discard: list[str] = []
        self.current = 0
        self.round = 0
        self.phase = "draw"
        self.bomber: int | None = None
        self.recipient: int | None = None
        self.winner: int | None = None
        self.winner_element: str | None = None
        self.logs: list[str] = []
        self._deal()

    @classmethod
    def new(cls, player_count=3, names=None, seed=None):
        if player_count not in (3, 4):
            raise GameError("本遊戲支援 3～4 位玩家。")
        if names is not None and not isinstance(names, list):
            raise GameError("玩家名稱必須是清單。")
        return cls(player_count, names, seed)

    def _log(self, message):
        self.logs.insert(0, message)
        self.logs = self.logs[:50]

    def _take(self):
        """抽一張；主牌堆空時回收棄牌堆並洗牌。"""
        if not self.deck:
            if not self.discard:
                return None
            self.deck = self.discard[:]
            self.discard.clear()
            self.rng.shuffle(self.deck)
            self._log("♻️ 牌堆用完，棄牌堆已回收並重新洗牌。")
        return self.deck.pop()

    def _draw_non_bomb(self, reason: str):
        """補牌時若抽到炸彈，放回牌堆洗牌後重抽；炸彈不連鎖觸發。"""
        while True:
            card = self._take()
            if card is None:
                return None
            if card == BOMB:
                self.deck.append(card)
                self.rng.shuffle(self.deck)
                self._log(f"💣 {reason}時抽到炸彈，已放回牌堆並洗牌重抽。")
                # 若剩餘牌全部都是炸彈，優先併入棄牌堆再洗牌；
                # 若仍沒有元素牌才安全結束，避免無限重抽。
                if self.deck and all(item == BOMB for item in self.deck):
                    if self.discard:
                        self.deck.extend(self.discard)
                        self.discard.clear()
                        self.rng.shuffle(self.deck)
                        self._log("♻️ 牌堆只剩炸彈，已與棄牌區合併洗牌。")
                    if self.deck and all(item == BOMB for item in self.deck):
                        return None
                continue
            return card

    def _deal(self):
        for player in self.players:
            for _ in range(3):
                card = self._draw_non_bomb("起手發牌")
                if card is None:
                    raise GameError("牌量不足，無法完成起手發牌。")
                player.hand.append(card)
        self._log("🌈 遊戲開始！每位玩家已取得 3 張起始牌。")
        # 極低機率的起手三連也必須視為達成勝利條件。
        for index in range(len(self.players)):
            if self._check_winner(index):
                break

    def _check_winner(self, player_index):
        counts = Counter(card for card in self.players[player_index].hand if card in ELEMENTS)
        for element in ELEMENTS:
            if counts[element] >= 3:
                self.winner = player_index
                self.winner_element = element
                self.phase = "won"
                self._log(f"🏆 {self.players[player_index].name} 集滿三張{element}，過關！")
                return True
        return False

    def _finish_bomb_turn(self):
        # 炸彈人補牌後，炸彈回合結束；接收者完成額外正常抽棄後才輪到下一位。
        self.current = (self.bomber + 1) % len(self.players)
        self._log("✨ 炸彈事件完成，輪到下一位玩家。")
        self.bomber = None
        self.recipient = None
        self.phase = "draw"

    def act(self, action, data=None):
        data = data or {}
        if self.phase in ("won", "over"):
            raise GameError("遊戲已結束，請重新開始。")

        if action == "draw":
            if self.phase != "draw":
                raise GameError("現在不是一般抽牌階段。")
            self.round += 1
            card = self._take()
            if card is None:
                self.phase = "over"
                self._log("牌堆與棄牌堆都沒有牌，遊戲結束。")
                return "deck_empty"
            if card == BOMB:
                self.deck.append(card)
                self.rng.shuffle(self.deck)
                self.bomber = self.current
                self.phase = "slap"
                self._log(f"💥 {self.players[self.bomber].name} 抽到碰碰炸彈！炸彈已放回牌堆並洗牌，其他玩家搶拍桌。")
                return "bomb"
            self.players[self.current].hand.append(card)
            self._log(f"🃏 {self.players[self.current].name} 抽到 {card}。")
            if not self._check_winner(self.current):
                self.phase = "discard"
            return "drawn"

        if action == "slap":
            if self.phase != "slap":
                raise GameError("目前沒有炸彈事件。")
            try:
                index = int(data.get("player_index"))
            except (TypeError, ValueError):
                raise GameError("請選擇最快拍桌的玩家。")
            if not 0 <= index < len(self.players) or index == self.bomber:
                raise GameError("抽到炸彈的玩家不能成為最快拍桌者。")
            bomber_hand = self.players[self.bomber].hand
            eligible = [i for i, card in enumerate(bomber_hand) if card in ELEMENTS]
            if not eligible:
                self.phase = "over"
                self._log("炸彈人沒有可轉交的元素牌，遊戲結束。")
                return "no_transfer_card"
            card = bomber_hand.pop(self.rng.choice(eligible))
            self.players[index].hand.append(card)
            self.recipient = index
            self.phase = "recipient_discard"
            self._log(f"✋ {self.players[index].name} 最快拍桌，從炸彈人處隨機獲得一張{card}，請先棄置一張。")
            return "slap_recorded"

        if action == "recipient_extra_draw":
            if self.phase != "recipient_extra_draw":
                raise GameError("現在不是接收者的額外抽牌階段。")
            card = self._draw_non_bomb("接收者額外抽牌")
            if card is None:
                self.phase = "over"
                self._log("沒有可用牌讓接收者額外抽牌，遊戲結束。")
                return "deck_empty"
            self.players[self.recipient].hand.append(card)
            self._log(f"🃏 {self.players[self.recipient].name} 額外抽到 {card}，請再棄置一張。")
            if not self._check_winner(self.recipient):
                self.phase = "recipient_extra_discard"
            return "extra_drawn"

        if action == "discard":
            if self.phase not in ("discard", "recipient_discard", "recipient_extra_discard"):
                raise GameError("現在不是棄牌階段。")
            phase_before = self.phase
            who = self.current if phase_before == "discard" else self.recipient
            try:
                card_index = int(data.get("card_index"))
            except (TypeError, ValueError):
                raise GameError("請選擇要棄置的手牌。")
            hand = self.players[who].hand
            if not 0 <= card_index < len(hand):
                raise GameError("選取的手牌不存在。")
            card = hand.pop(card_index)
            self.discard.append(card)
            self._log(f"🗑️ {self.players[who].name} 棄置 {card}。")

            if self._check_winner(who):
                return "winner"
            if phase_before == "discard":
                self.current = (self.current + 1) % len(self.players)
                self.phase = "draw"
                return "discarded"
            if phase_before == "recipient_discard":
                # 接收者先回到 3 張；炸彈人再補回剛才送出的 1 張。
                replacement = self._draw_non_bomb("炸彈人補牌")
                if replacement is None:
                    self.phase = "over"
                    self._log("沒有可用牌讓炸彈人補牌，遊戲結束。")
                    return "deck_empty"
                self.players[self.bomber].hand.append(replacement)
                self._log(f"🎴 {self.players[self.bomber].name} 補抽 {replacement}，手牌回到 3 張。")
                if self._check_winner(self.bomber):
                    return "winner"
                self.phase = "recipient_extra_draw"
                return "bomber_refilled"
            if phase_before == "recipient_extra_discard":
                self._finish_bomb_turn()
                return "bomb_completed"

        raise GameError("未知的遊戲操作。")

    def to_dict(self):
        return {
            "game_id": self.game_id,
            "players": [{"name": p.name, "hand": p.hand[:], "hand_count": len(p.hand)} for p in self.players],
            "deck_count": len(self.deck), "discard_count": len(self.discard),
            "discard_top": self.discard[-1] if self.discard else None,
            "current": self.current, "round": self.round, "phase": self.phase,
            "bomber": self.bomber, "recipient": self.recipient,
            "winner": self.winner,
            "winner_name": self.players[self.winner].name if self.winner is not None else None,
            "winner_element": self.winner_element, "logs": self.logs[:],
            "instructions": self._instructions(),
        }

    def _instructions(self):
        if self.phase == "draw": return f"輪到 {self.players[self.current].name}：抽一張牌。"
        if self.phase == "discard": return f"{self.players[self.current].name}：請選一張手牌棄置。"
        if self.phase == "slap": return f"{self.players[self.bomber].name} 抽到炸彈！其他玩家搶拍桌。"
        if self.phase == "recipient_discard": return f"{self.players[self.recipient].name} 最快拍桌，請先棄置一張牌。"
        if self.phase == "recipient_extra_draw": return f"{self.players[self.recipient].name}：請進行額外抽牌。"
        if self.phase == "recipient_extra_discard": return f"{self.players[self.recipient].name}：請再棄置一張牌。"
        if self.phase == "won": return f"恭喜 {self.players[self.winner].name} 獲勝！"
        return "遊戲結束，請重新開始。"
