import asyncio
import json
from .game import OnTheSpectrumGame
from .models import Phase
from phone_ui.screens import send_screen, send_data


class GameSession:
    def __init__(self, manager, players):
        self.manager = manager
        self.game = OnTheSpectrumGame(players)
        self.started = False

    async def start(self):
        if self.started:
            return
        self.started = True
        print(f"[spectrum] Game starting with {len(self.game.players)} players")
        self.game.phase = Phase.QUESTION_WRITING
        await self.run_loop()

    async def run_loop(self):
        while not self.game.game_over:
            phase = self.game.phase
            if phase == Phase.QUESTION_WRITING:
                await self.question_writing_phase()
            elif phase == Phase.PICKING:
                await self.picking_phase()
            elif phase == Phase.CLUE_GIVING:
                await self.clue_giving_phase()
            elif phase == Phase.GUESSING:
                await self.guessing_phase()
            elif phase == Phase.ROUND_RESULT:
                await self.round_result_phase()
            elif phase == Phase.PRESENTATION:
                await self.presentation_phase()
            elif phase == Phase.END:
                await self.end_phase()
            else:
                break
        print("[spectrum] Game loop ended")

    # ── Question Writing ──

    async def question_writing_phase(self):
        print("[spectrum] === QUESTION WRITING ===")

        for player in self.game.players:
            await send_screen(self.manager, player.id, "on_the_spectrum/writing", {
                "questions_needed": str(self.game.questions_per_player),
            })

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "QUESTION_WRITING",
            "players": [p.to_dict() for p in self.game.players],
            "questions_per_player": self.game.questions_per_player,
        })

        # Wait for all questions
        while not self.game.all_questions_submitted():
            # Update TV with progress
            submitted = sum(self.game.questions_submitted.get(p.id, 0) for p in self.game.players)
            total = len(self.game.players) * self.game.questions_per_player
            await self.manager.send("tv", {
                "type": "game_state",
                "phase": "QUESTION_WRITING",
                "submitted": submitted,
                "total": total,
            })
            await asyncio.sleep(0.5)

        print(f"[spectrum] All questions submitted ({len(self.game.questions)} total)")
        self.game.setup_rounds()
        self.game.phase = Phase.PICKING

    # ── Picking ──

    async def picking_phase(self):
        question, picker, clue_giver = self.game.start_round()
        print(f"[spectrum] === ROUND {self.game.round_index + 1}/{self.game.total_rounds} ===")
        print(f"[spectrum] Question: {question.text}")
        print(f"[spectrum] Picker: {picker.name}, Clue giver: {clue_giver.name}")

        # Send picker the slider
        await send_screen(self.manager, picker.id, "on_the_spectrum/picking", {
            "question_text": question.text,
            "low_label": question.low_label,
            "high_label": question.high_label,
            "round_num": str(self.game.round_index + 1),
            "total_rounds": str(self.game.total_rounds),
        })

        # Others see the question and wait
        for player in self.game.players:
            if player.id == picker.id:
                continue
            role = "clue_giver" if player.id == clue_giver.id else "guesser"
            await send_screen(self.manager, player.id, "on_the_spectrum/waiting", {
                "question_text": question.text,
                "low_label": question.low_label,
                "high_label": question.high_label,
                "status_text": f"{picker.name} is choosing a number...",
                "your_role": "Clue Giver" if role == "clue_giver" else "Guesser",
                "round_num": str(self.game.round_index + 1),
                "total_rounds": str(self.game.total_rounds),
            })

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "PICKING",
            "round": self.game.round_index + 1,
            "total_rounds": self.game.total_rounds,
            "question": question.to_dict(),
            "picker_name": picker.name,
            "players": [p.to_dict() for p in self.game.players],
        })

        while not self.game.target_set():
            await asyncio.sleep(0.1)

        print(f"[spectrum] Target set: {self.game.current_target}")
        self.game.phase = Phase.CLUE_GIVING

    # ── Clue Giving ──

    async def clue_giving_phase(self):
        print("[spectrum] === CLUE GIVING ===")
        question = self.game.current_question()
        clue_giver = next(p for p in self.game.players if p.id == self.game.current_clue_giver_id)

        # Send clue giver the question + target
        await send_screen(self.manager, clue_giver.id, "on_the_spectrum/clue_giving", {
            "question_text": question.text,
            "low_label": question.low_label,
            "high_label": question.high_label,
            "target": str(self.game.current_target),
        })

        # Others wait
        for player in self.game.players:
            if player.id == clue_giver.id:
                continue
            await send_screen(self.manager, player.id, "on_the_spectrum/waiting", {
                "question_text": question.text,
                "low_label": question.low_label,
                "high_label": question.high_label,
                "status_text": f"{clue_giver.name} is writing a clue...",
                "your_role": "Picker" if player.id == self.game.current_picker_id else "Guesser",
                "round_num": str(self.game.round_index + 1),
                "total_rounds": str(self.game.total_rounds),
            })

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "CLUE_GIVING",
            "question": question.to_dict(),
            "clue_giver_name": clue_giver.name,
        })

        while not self.game.clue_set():
            await asyncio.sleep(0.1)

        print(f"[spectrum] Clue: \"{self.game.current_clue}\"")
        self.game.phase = Phase.GUESSING

    # ── Guessing ──

    async def guessing_phase(self):
        print("[spectrum] === GUESSING ===")
        question = self.game.current_question()
        guessers = self.game.guessers()

        # Send guessers the question + clue + slider
        for player in guessers:
            await send_screen(self.manager, player.id, "on_the_spectrum/guessing", {
                "question_text": question.text,
                "low_label": question.low_label,
                "high_label": question.high_label,
                "clue": self.game.current_clue,
            })

        # Picker and clue giver wait
        picker = next(p for p in self.game.players if p.id == self.game.current_picker_id)
        clue_giver = next(p for p in self.game.players if p.id == self.game.current_clue_giver_id)
        for player in (picker, clue_giver):
            await send_screen(self.manager, player.id, "on_the_spectrum/waiting", {
                "question_text": question.text,
                "low_label": question.low_label,
                "high_label": question.high_label,
                "status_text": "Players are guessing...",
                "your_role": "Picker" if player.id == picker.id else "Clue Giver",
                "round_num": str(self.game.round_index + 1),
                "total_rounds": str(self.game.total_rounds),
            })

        await self.manager.send("tv", {
            "type": "phase",
            "phase": "GUESSING",
            "question": question.to_dict(),
            "clue": self.game.current_clue,
            "guessers": [p.name for p in guessers],
        })

        while not self.game.all_guesses_in():
            await asyncio.sleep(0.1)

        print(f"[spectrum] All guesses in: {self.game.current_guesses}")
        self.game.phase = Phase.ROUND_RESULT

    # ── Round Result ──

    async def round_result_phase(self):
        print("[spectrum] === ROUND RESULT ===")
        result = self.game.score_round()
        pbi = self.game.players_by_id()
        result_dict = result.to_dict(pbi)

        # Send result to TV
        await self.manager.send("tv", {
            "type": "phase",
            "phase": "ROUND_RESULT",
            "result": result_dict,
            "scoreboard": self.game.get_scoreboard(),
        })

        # Send result screen to all phones
        result_json = json.dumps(result_dict)
        scoreboard_json = json.dumps(self.game.get_scoreboard())
        for player in self.game.players:
            await send_screen(self.manager, player.id, "on_the_spectrum/round_result", {
                "result_json": result_json,
                "scoreboard_json": scoreboard_json,
            })

        for pid, points in result.scores.items():
            p = pbi.get(pid)
            print(f"[spectrum]   {p.name if p else pid}: +{points} pts")

        await asyncio.sleep(6)

        if self.game.advance_round():
            self.game.phase = Phase.PICKING
        else:
            self.game.check_end_conditions()
            self.game.phase = Phase.PRESENTATION

    # ── Presentation ──

    async def presentation_phase(self):
        print("[spectrum] === PRESENTATION ===")
        presentation = self.game.get_presentation()

        for i, slide in enumerate(presentation):
            print(f"[spectrum] Slide {i + 1}/{len(presentation)}: {slide['question']['text']}")
            await self.manager.send("tv", {
                "type": "phase",
                "phase": "PRESENTATION",
                "slide_index": i,
                "total_slides": len(presentation),
                "slide": slide,
            })

            slide_json = json.dumps(slide)
            for player in self.game.players:
                await send_data(self.manager, player.id, {
                    "presentation_slide": True,
                    "slide_index": i,
                    "total_slides": len(presentation),
                    "slide_json": slide_json,
                })

            await asyncio.sleep(6)

        self.game.phase = Phase.END

    # ── End ──

    async def end_phase(self):
        print(f"[spectrum] === GAME END ===")
        print(f"[spectrum] Winner: {self.game.winner}")

        scoreboard = self.game.get_scoreboard()
        for i, p in enumerate(scoreboard):
            print(f"[spectrum]   #{i + 1} {p['name']}: {p['score']} pts")

        await self.manager.send("tv", {
            "type": "game_end",
            "winner": self.game.winner,
            "players": scoreboard,
        })

        scoreboard_json = json.dumps(scoreboard)
        for player in self.game.players:
            await send_screen(self.manager, player.id, "end", {
                "winner": self.game.winner,
                "players_json": scoreboard_json,
            })

        self.game.game_over = True

    # ── Player Messages ──

    async def handle_player_message(self, player_id, msg):
        msg_type = msg.get("type")

        if msg_type == "submit_question":
            text = msg.get("text", "").strip()
            low = msg.get("low_label", "1").strip()
            high = msg.get("high_label", "100").strip()
            if text:
                ok = self.game.submit_question(player_id, text, low, high)
                remaining = self.game.player_questions_remaining(player_id)
                print(f"[spectrum] Question from {player_id}: \"{text}\" ({remaining} remaining)")
                await send_data(self.manager, player_id, {
                    "question_accepted": ok,
                    "remaining": remaining,
                })

        elif msg_type == "set_target":
            target = msg.get("target")
            if target is not None and player_id == self.game.current_picker_id:
                self.game.set_target(target)
                print(f"[spectrum] Target set by {player_id}: {self.game.current_target}")

        elif msg_type == "set_clue":
            clue = msg.get("clue", "").strip()
            if clue and player_id == self.game.current_clue_giver_id:
                self.game.set_clue(clue)
                print(f"[spectrum] Clue from {player_id}: \"{clue}\"")

        elif msg_type == "submit_guess":
            guess = msg.get("guess")
            if guess is not None:
                ok = self.game.submit_guess(player_id, guess)
                if ok:
                    print(f"[spectrum] Guess from {player_id}: {guess}")
