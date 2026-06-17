import asyncio
import json
from .game import PenneGame
from .models import Phase
from phone_ui.screens import send_screen


class GameSession:
    def __init__(self, manager, players):
        self.manager = manager
        self.game = PenneGame(players)
        self.started = False

    async def start(self):
        if self.started:
            return
        self.started = True
        print(f"[penne] Game starting with {len(self.game.players)} players")
        self.game.phase = Phase.PICK_QUESTIONER
        await self.run_loop()

    async def run_loop(self):
        while not self.game.game_over:
            print(f"[penne] Phase: {self.game.phase.name}")
            if self.game.phase == Phase.PICK_QUESTIONER:
                await self.pick_questioner_phase()
            elif self.game.phase == Phase.QUESTION_CRAFTING:
                await self.question_crafting_phase()
            elif self.game.phase == Phase.ANSWERING:
                await self.answering_phase()
            elif self.game.phase == Phase.RESULTS:
                await self.results_phase()
            elif self.game.phase == Phase.END:
                await self.end_phase()
            else:
                break

    async def pick_questioner_phase(self):
        # TODO: select round type, target split, send to TV
        self.game.phase = Phase.QUESTION_CRAFTING

    async def question_crafting_phase(self):
        # TODO: send questioner screen, wait for submission
        while self.game.current_question is None:
            await asyncio.sleep(0.1)
        self.game.phase = Phase.ANSWERING

    async def answering_phase(self):
        # TODO: send answering screen to all non-questioners, wait for answers
        while not self.game.all_answers_in():
            await asyncio.sleep(0.1)
        self.game.phase = Phase.RESULTS

    async def results_phase(self):
        # TODO: calculate split, score, send results to TV and phones
        score = self.game.calculate_score()
        questioner = self.game.get_questioner()
        questioner.score += score

        self.game.check_end_conditions()
        if self.game.game_over:
            self.game.phase = Phase.END
        else:
            self.game.round += 1
            self.game.advance_questioner()
            self.game.current_question = None
            self.game.current_answers = None
            self.game.answers = {}
            self.game.phase = Phase.PICK_QUESTIONER

    async def end_phase(self):
        # TODO: send end screen to TV and phones
        all_players = [
            {**p.to_dict(), "score": p.score}
            for p in self.game.players
        ]
        await self.manager.send("tv", {
            "type": "game_end",
            "winner": self.game.winner,
            "players": all_players,
        })
        players_json = json.dumps(all_players)
        for player in self.game.players:
            await send_screen(self.manager, player.id, "end", {
                "winner": self.game.winner,
                "players_json": players_json,
            })
        self.game.game_over = True

    async def handle_player_message(self, player_id, msg):
        msg_type = msg.get("type")

        if msg_type == "submit_question":
            if player_id != self.game.get_questioner().id:
                return
            question = msg.get("question", "")
            answers = msg.get("answers", [])
            if question and len(answers) >= 2:
                self.game.set_question(question, answers)

        elif msg_type == "answer":
            choice = msg.get("choice")
            if choice is not None:
                try:
                    self.game.register_answer(player_id, choice)
                except ValueError:
                    pass
