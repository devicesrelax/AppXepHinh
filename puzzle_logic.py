from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

Pos = Tuple[int, int]  # (row, col); extra parking slot is (-1, 0)
PARKING_POS: Pos = (-1, 0)
EMPTY: int = -1


@dataclass(frozen=True)
class SlideMove:
    """Represents a single or multi-tile slide into the empty slot."""

    tiles_moved: List[Tuple[int, Pos, Pos]]  # [(tile_id, from_pos, to_pos), ...]
    prev_empty: Pos
    new_empty: Pos


class SlidingPuzzleWithSlot:
    """
    Models the classic retro plastic sliding puzzle:
    - Main grid of `rows x cols` tiles (default 5 rows x 3 cols = 15 tiles).
    - 1 extra parking slot at `(-1, 0)` directly above `(0, 0)`.
    - Solved state: every tile `r * cols + c` is at `(r, c)` and `(-1, 0)` is EMPTY.
    """

    def __init__(self, rows: int = 5, cols: int = 3) -> None:
        if rows < 2 or cols < 2:
            raise ValueError("Grid dimensions must be at least 2x2.")
        self.rows = rows
        self.cols = cols
        self.board: Dict[Pos, int] = {}
        self.empty_pos: Pos = PARKING_POS
        self.move_count: int = 0
        self._undo_stack: List[SlideMove] = []
        self.reset_solved()

    def is_valid_pos(self, pos: Pos) -> bool:
        r, c = pos
        if r == -1 and c == 0:
            return True
        return 0 <= r < self.rows and 0 <= c < self.cols

    def all_positions(self) -> List[Pos]:
        positions: List[Pos] = [PARKING_POS]
        for r in range(self.rows):
            for c in range(self.cols):
                positions.append((r, c))
        return positions

    def reset_solved(self) -> None:
        self.board.clear()
        self.board[PARKING_POS] = EMPTY
        for r in range(self.rows):
            for c in range(self.cols):
                self.board[(r, c)] = r * self.cols + c
        self.empty_pos = PARKING_POS
        self.move_count = 0
        self._undo_stack.clear()

    def is_solved(self) -> bool:
        if self.empty_pos != PARKING_POS:
            return False
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board.get((r, c)) != r * self.cols + c:
                    return False
        return True

    def can_slide(self, target_pos: Pos) -> bool:
        if not self.is_valid_pos(target_pos) or target_pos == self.empty_pos:
            return False
        tr, tc = target_pos
        er, ec = self.empty_pos
        if tc == ec:
            # Every cell between tr and er in this column must be valid
            step = 1 if tr > er else -1
            for r in range(er + step, tr + step, step):
                if not self.is_valid_pos((r, tc)):
                    return False
            return True
        if tr == er:
            # Row -1 only has col 0, so tr == er only triggers for tr >= 0
            step = 1 if tc > ec else -1
            for c in range(ec + step, tc + step, step):
                if not self.is_valid_pos((tr, c)):
                    return False
            return True
        return False

    def slide_at(self, target_pos: Pos, record_history: bool = True) -> Optional[SlideMove]:
        """
        Slides one or more contiguous tiles from `target_pos` toward `self.empty_pos`.
        Returns a `SlideMove` describing the shifted tiles for smooth animation, or None if invalid.
        """
        if not self.can_slide(target_pos):
            return None

        tr, tc = target_pos
        er, ec = self.empty_pos
        prev_empty = self.empty_pos
        tiles_moved: List[Tuple[int, Pos, Pos]] = []

        if tc == ec:
            step = 1 if tr > er else -1
            cur_r = er
            while cur_r != tr:
                nxt_r = cur_r + step
                from_pos = (nxt_r, tc)
                to_pos = (cur_r, tc)
                tile_id = self.board[from_pos]
                self.board[to_pos] = tile_id
                tiles_moved.append((tile_id, from_pos, to_pos))
                cur_r = nxt_r
        else:
            step = 1 if tc > ec else -1
            cur_c = ec
            while cur_c != tc:
                nxt_c = cur_c + step
                from_pos = (tr, nxt_c)
                to_pos = (tr, cur_c)
                tile_id = self.board[from_pos]
                self.board[to_pos] = tile_id
                tiles_moved.append((tile_id, from_pos, to_pos))
                cur_c = nxt_c

        self.board[target_pos] = EMPTY
        self.empty_pos = target_pos

        if record_history:
            self.move_count += len(tiles_moved)
            self._undo_stack.append(
                SlideMove(tiles_moved=tiles_moved, prev_empty=prev_empty, new_empty=target_pos)
            )

        return SlideMove(tiles_moved=tiles_moved, prev_empty=prev_empty, new_empty=target_pos)

    def slide_direction(self, dr: int, dc: int) -> Optional[SlideMove]:
        """
        Slides a single neighbor tile into the empty space in direction `(dr, dc)`.
        For example, pressing UP `(dr=-1, dc=0)` moves the tile at `(er+1, ec)` UP into `(er, ec)`.
        """
        er, ec = self.empty_pos
        source_pos = (er - dr, ec - dc)
        if self.can_slide(source_pos):
            return self.slide_at(source_pos, record_history=True)
        return None

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def undo(self) -> Optional[SlideMove]:
        if not self._undo_stack:
            return None
        last = self._undo_stack.pop()
        reverse_moves: List[Tuple[int, Pos, Pos]] = []
        # Undo in reverse order so tiles shift back cleanly
        for tile_id, orig_from, orig_to in reversed(last.tiles_moved):
            self.board[orig_from] = tile_id
            reverse_moves.append((tile_id, orig_to, orig_from))
        self.board[last.prev_empty] = EMPTY
        self.empty_pos = last.prev_empty
        self.move_count = max(0, self.move_count - len(last.tiles_moved))
        return SlideMove(
            tiles_moved=reverse_moves,
            prev_empty=last.new_empty,
            new_empty=last.prev_empty,
        )

    def _main_grid_neighbors(self, pos: Pos) -> List[Pos]:
        r, c = pos
        out: List[Pos] = []
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                out.append((nr, nc))
        return out

    def shuffle(self, rng: Optional[random.Random] = None) -> None:
        """
        Physically faithful shuffle:
        1. Starts from solved state.
        2. Pushes tile (0, 0) up into the parking slot (-1, 0).
        3. Executes random non-reversing legal slides across the main grid.
        4. Walks empty back to (0, 0) and pulls tile (0, 0) back down so (-1, 0) starts empty,
           matching the real plastic toy out of the box while guaranteeing 100% solvability.
        """
        rand = rng or random.Random()
        total_main = self.rows * self.cols
        walk_steps = max(120, total_main * 20)

        for _attempt in range(5):
            self.reset_solved()
            # Step 1: Move tile at (0, 0) up into (-1, 0)
            self.slide_at((0, 0), record_history=False)

            # Step 2: Random walk on main grid
            prev_empty: Optional[Pos] = None
            for _ in range(walk_steps):
                candidates = self._main_grid_neighbors(self.empty_pos)
                if prev_empty in candidates and len(candidates) > 1:
                    candidates.remove(prev_empty)
                nxt = rand.choice(candidates)
                prev_empty = self.empty_pos
                self.slide_at(nxt, record_history=False)

            # Step 3: Bring empty cell back to (0, 0) on the main grid
            while self.empty_pos[0] > 0:
                self.slide_at((self.empty_pos[0] - 1, self.empty_pos[1]), record_history=False)
            while self.empty_pos[1] > 0:
                self.slide_at((self.empty_pos[0], self.empty_pos[1] - 1), record_history=False)

            # Step 4: Pull tile #0 back down from (-1, 0) to (0, 0) so parking slot is empty
            self.slide_at(PARKING_POS, record_history=False)

            # Verify sufficient scramble (at least 40% of remaining tiles displaced)
            displaced = sum(
                1
                for r in range(self.rows)
                for c in range(self.cols)
                if self.board[(r, c)] != r * self.cols + c
            )
            if displaced >= max(3, (total_main - 1) // 2):
                break

        self.move_count = 0
        self._undo_stack.clear()
