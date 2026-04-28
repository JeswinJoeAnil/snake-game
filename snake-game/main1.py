import turtle
import time
import random

# ── Configuration ────────────────────────────────────────────────────────────
WINDOW_W, WINDOW_H = 620, 680
GRID_SIZE          = 20
GRID_W             = 28   # number of cells horizontally
GRID_H             = 28   # number of cells vertically
BORDER             = 10   # pixel padding around grid

# Difficulty settings: (base_delay, speed_increase_per_food)
DIFFICULTIES = {
    "Easy":   (0.15, 0.0005),
    "Medium": (0.10, 0.001),
    "Hard":   (0.07, 0.002),
}

# Colour palette
BG_COLOR        = "#0d1117"
GRID_COLOR      = "#161b22"
BORDER_COLOR    = "#30363d"
HEAD_COLOR      = "#39d353"
BODY_COLOR      = "#26a641"
TAIL_COLOR      = "#196127"
FOOD_COLOR      = "#f78166"
BONUS_COLOR     = "#ffa657"
TEXT_COLOR      = "#e6edf3"
DIM_COLOR       = "#8b949e"
SCORE_BG        = "#161b22"

# ── Helpers ──────────────────────────────────────────────────────────────────
def grid_to_px(col, row):
    """Convert grid cell (col, row) to pixel centre."""
    x = BORDER + col * GRID_SIZE - WINDOW_W // 2 + GRID_SIZE // 2
    y = WINDOW_H // 2 - BORDER - row * GRID_SIZE - GRID_SIZE // 2 - 40
    return x, y

def random_food_pos(occupied):
    while True:
        col = random.randint(0, GRID_W - 1)
        row = random.randint(0, GRID_H - 1)
        if (col, row) not in occupied:
            return col, row

# ── Game class ────────────────────────────────────────────────────────────────
class SnakeGame:
    def __init__(self):
        self.wn = turtle.Screen()
        self.wn.title("🐍  Snake  —  Use WASD or Arrow Keys")
        self.wn.bgcolor(BG_COLOR)
        self.wn.setup(width=WINDOW_W, height=WINDOW_H)
        self.wn.tracer(0)

        self.difficulty    = "Medium"
        self.base_delay, self.speed_inc = DIFFICULTIES[self.difficulty]
        self.delay         = self.base_delay
        self.score         = 0
        self.high_score    = 0
        self.paused        = False
        self.game_over     = False
        self.running       = False
        self.bonus_active  = False
        self.bonus_timer   = 0
        self.bonus_cell    = None

        self._build_static_ui()
        self._bind_keys()
        self._show_start_screen()

    # ── UI helpers ────────────────────────────────────────────────────────────
    def _make_pen(self, shape="square", color=TEXT_COLOR, visible=False):
        t = turtle.Turtle()
        t.speed(0); t.shape(shape); t.color(color)
        t.penup(); t.hideturtle()
        if visible: t.showturtle()
        return t

    def _build_static_ui(self):
        """Draw the permanent grid border and score area (never redrawn)."""
        self.border_pen = self._make_pen()
        self._draw_border()

        self.score_pen  = self._make_pen()
        self.msg_pen    = self._make_pen()
        self.sub_pen    = self._make_pen()
        self.diff_pen   = self._make_pen()

    def _draw_border(self):
        p = self.border_pen
        p.color(BORDER_COLOR)
        p.pensize(2)
        # Calculate border rectangle
        left  = -WINDOW_W // 2 + BORDER
        right =  WINDOW_W // 2 - BORDER
        top   =  WINDOW_H // 2 - BORDER - 40
        bot   = -WINDOW_H // 2 + BORDER + 50
        p.penup(); p.goto(left, top)
        p.pendown()
        for corner in [(right, top), (right, bot), (left, bot), (left, top)]:
            p.goto(*corner)
        p.penup()

    def _update_score_display(self):
        p = self.score_pen
        p.clear()
        p.goto(0, WINDOW_H // 2 - 32)
        p.color(TEXT_COLOR)
        p.write(
            f"SCORE  {self.score:04d}     HIGH  {self.high_score:04d}     [{self.difficulty}]",
            align="center", font=("Courier", 13, "bold")
        )
        p.goto(0, WINDOW_H // 2 - 50)
        p.color(DIM_COLOR)
        p.write("P = pause   R = restart   1/2/3 = difficulty",
                align="center", font=("Courier", 9, "normal"))

    def _show_start_screen(self):
        self.msg_pen.clear(); self.sub_pen.clear()
        self.msg_pen.goto(0, 60)
        self.msg_pen.color(HEAD_COLOR)
        self.msg_pen.write("🐍  SNAKE", align="center", font=("Courier", 36, "bold"))

        self.sub_pen.goto(0, 10)
        self.sub_pen.color(DIM_COLOR)
        self.sub_pen.write("WASD or Arrow Keys to move", align="center",
                           font=("Courier", 13, "normal"))
        self.sub_pen.goto(0, -15)
        self.sub_pen.color(TEXT_COLOR)
        self.sub_pen.write("Press  SPACE  to start", align="center",
                           font=("Courier", 14, "bold"))
        self.sub_pen.goto(0, -45)
        self.sub_pen.color(DIM_COLOR)
        self.sub_pen.write("1 = Easy   2 = Medium   3 = Hard",
                           align="center", font=("Courier", 11, "normal"))
        self._update_score_display()
        self.wn.update()

    def _show_game_over(self):
        self.msg_pen.clear(); self.sub_pen.clear()
        self.msg_pen.goto(0, 40)
        self.msg_pen.color(FOOD_COLOR)
        self.msg_pen.write("GAME OVER", align="center", font=("Courier", 30, "bold"))
        self.sub_pen.goto(0, 0)
        self.sub_pen.color(TEXT_COLOR)
        self.sub_pen.write(f"Score: {self.score}   Best: {self.high_score}",
                           align="center", font=("Courier", 14, "normal"))
        self.sub_pen.goto(0, -30)
        self.sub_pen.color(DIM_COLOR)
        self.sub_pen.write("Press  R  to restart  or  SPACE  to start",
                           align="center", font=("Courier", 12, "normal"))
        self.wn.update()

    def _show_pause(self):
        self.msg_pen.clear()
        self.msg_pen.goto(0, 20)
        self.msg_pen.color(BONUS_COLOR)
        self.msg_pen.write("⏸  PAUSED", align="center", font=("Courier", 26, "bold"))

    # ── Snake segments ────────────────────────────────────────────────────────
    def _new_segment(self, color=BODY_COLOR):
        t = turtle.Turtle()
        t.speed(0); t.shape("square")
        t.color(color); t.penup()
        # Shrink segment slightly for visual grid gap
        t.shapesize(stretch_wid=0.85, stretch_len=0.85)
        t.hideturtle()
        return t

    def _place_turtle(self, t, col, row, show=True):
        x, y = grid_to_px(col, row)
        t.goto(x, y)
        if show: t.showturtle()

    # ── Initialise / reset a round ────────────────────────────────────────────
    def _init_round(self):
        # Clear old sprites
        if hasattr(self, "head"):
            self.head.hideturtle()
            for s in self.segments: s.hideturtle()
        if hasattr(self, "food_turtle"):
            self.food_turtle.hideturtle()
        if hasattr(self, "bonus_turtle"):
            self.bonus_turtle.hideturtle()

        self.msg_pen.clear(); self.sub_pen.clear()

        # Snake starts in the middle going right (3 cells long)
        mid_col, mid_row = GRID_W // 2, GRID_H // 2
        self.snake_cells = [(mid_col, mid_row),
                            (mid_col - 1, mid_row),
                            (mid_col - 2, mid_row)]
        self.direction    = (1, 0)
        self.next_dir     = (1, 0)

        # Head
        self.head = self._new_segment(HEAD_COLOR)
        self.head.shapesize(stretch_wid=0.9, stretch_len=0.9)
        self._place_turtle(self.head, *self.snake_cells[0])

        # Body segments
        self.segments = []
        for i, cell in enumerate(self.snake_cells[1:]):
            color = BODY_COLOR if i < len(self.snake_cells) - 2 else TAIL_COLOR
            seg = self._new_segment(color)
            self._place_turtle(seg, *cell)
            self.segments.append(seg)

        # Food
        self.food_turtle = self._new_segment(FOOD_COLOR)
        self.food_turtle.shape("circle")
        self.food_turtle.shapesize(0.7, 0.7)
        occupied = set(self.snake_cells)
        self.food_cell = random_food_pos(occupied)
        self._place_turtle(self.food_turtle, *self.food_cell)

        # Bonus food (hidden initially)
        self.bonus_turtle = self._new_segment(BONUS_COLOR)
        self.bonus_turtle.shape("circle")
        self.bonus_turtle.shapesize(0.85, 0.85)
        self.bonus_turtle.hideturtle()
        self.bonus_active  = False
        self.bonus_timer   = 0
        self.bonus_cell    = None
        self.food_count    = 0   # spawn bonus every 5 foods

        self.score     = 0
        self.delay     = self.base_delay
        self.paused    = False
        self.game_over = False
        self.running   = True
        self._update_score_display()

    # ── Key bindings ──────────────────────────────────────────────────────────
    def _bind_keys(self):
        wn = self.wn
        wn.listen()
        # Movement
        wn.onkeypress(lambda: self._set_dir(0, -1), "s")
        wn.onkeypress(lambda: self._set_dir(0,  1), "w")
        wn.onkeypress(lambda: self._set_dir(-1, 0), "a")
        wn.onkeypress(lambda: self._set_dir( 1, 0), "d")
        wn.onkeypress(lambda: self._set_dir(0, -1), "Down")
        wn.onkeypress(lambda: self._set_dir(0,  1), "Up")
        wn.onkeypress(lambda: self._set_dir(-1, 0), "Left")
        wn.onkeypress(lambda: self._set_dir( 1, 0), "Right")
        # Actions
        wn.onkeypress(self._toggle_pause, "p")
        wn.onkeypress(self._toggle_pause, "P")
        wn.onkeypress(self._restart,      "r")
        wn.onkeypress(self._restart,      "R")
        wn.onkeypress(self._space_press,  "space")
        # Difficulty
        wn.onkeypress(lambda: self._set_difficulty("Easy"),   "1")
        wn.onkeypress(lambda: self._set_difficulty("Medium"), "2")
        wn.onkeypress(lambda: self._set_difficulty("Hard"),   "3")

    def _set_dir(self, dc, dr):
        if not self.running or self.paused or self.game_over: return
        # Prevent 180° reversal
        if (dc, dr) != (-self.direction[0], -self.direction[1]):
            self.next_dir = (dc, dr)

    def _toggle_pause(self):
        if not self.running or self.game_over: return
        self.paused = not self.paused
        if self.paused:
            self._show_pause()
        else:
            self.msg_pen.clear()

    def _restart(self):
        if self.running or self.game_over:
            self._init_round()

    def _space_press(self):
        if not self.running:
            self._init_round()
        elif self.game_over:
            self._init_round()
        else:
            self._toggle_pause()

    def _set_difficulty(self, level):
        self.difficulty = level
        self.base_delay, self.speed_inc = DIFFICULTIES[level]
        self._update_score_display()

    # ── Game logic ────────────────────────────────────────────────────────────
    def _step(self):
        if self.paused or not self.running or self.game_over:
            return

        self.direction = self.next_dir
        dc, dr = self.direction
        head_col, head_row = self.snake_cells[0]
        new_col = head_col + dc
        new_row = head_row + dr

        # Wall collision
        if not (0 <= new_col < GRID_W and 0 <= new_row < GRID_H):
            self._end_game(); return

        # Self collision (skip last tail cell — it will move away)
        if (new_col, new_row) in set(self.snake_cells[:-1]):
            self._end_game(); return

        ate_food  = (new_col, new_row) == self.food_cell
        ate_bonus = self.bonus_active and (new_col, new_row) == self.bonus_cell

        # Grow or move
        self.snake_cells.insert(0, (new_col, new_row))
        if ate_food or ate_bonus:
            pass  # keep tail → snake grows
        else:
            self.snake_cells.pop()

        # Recolour all turtles efficiently
        self._redraw_snake()

        # Food eaten
        if ate_food:
            self.score     += 10
            self.food_count += 1
            if self.score > self.high_score:
                self.high_score = self.score
            self.delay = max(0.03, self.delay - self.speed_inc)
            occupied = set(self.snake_cells)
            if self.bonus_active: occupied.add(self.bonus_cell)
            self.food_cell = random_food_pos(occupied)
            self._place_turtle(self.food_turtle, *self.food_cell)
            # Spawn bonus every 5 foods
            if self.food_count % 5 == 0:
                self._spawn_bonus()
            self._update_score_display()

        # Bonus eaten
        if ate_bonus:
            self.score += 25
            if self.score > self.high_score:
                self.high_score = self.score
            self._despawn_bonus()
            self._update_score_display()

        # Bonus timeout
        if self.bonus_active:
            self.bonus_timer -= 1
            if self.bonus_timer <= 0:
                self._despawn_bonus()

    def _redraw_snake(self):
        cells = self.snake_cells
        n     = len(cells)

        # Ensure we have enough segment turtles
        while len(self.segments) < n - 1:
            seg = self._new_segment()
            self.segments.append(seg)

        # Position head
        self._place_turtle(self.head, *cells[0])
        self.head.color(HEAD_COLOR)

        # Position body segments
        for i in range(1, n):
            seg = self.segments[i - 1]
            # Gradient: bright green → dark green toward tail
            ratio = i / n
            if ratio < 0.5:
                color = BODY_COLOR
            else:
                color = TAIL_COLOR
            seg.color(color)
            self._place_turtle(seg, *cells[i])

        # Hide excess segments
        for i in range(n - 1, len(self.segments)):
            self.segments[i].hideturtle()

    def _spawn_bonus(self):
        occupied = set(self.snake_cells) | {self.food_cell}
        self.bonus_cell = random_food_pos(occupied)
        self._place_turtle(self.bonus_turtle, *self.bonus_cell)
        self.bonus_active = True
        self.bonus_timer  = int(50 / self.delay * 0.1) + 30  # ~3 seconds

    def _despawn_bonus(self):
        self.bonus_active = False
        self.bonus_cell   = None
        self.bonus_turtle.hideturtle()

    def _end_game(self):
        self.game_over = True
        self.running   = False
        self._show_game_over()

    # ── Main loop ─────────────────────────────────────────────────────────────
    def run(self):
        while True:
            self.wn.update()
            if self.running and not self.paused and not self.game_over:
                self._step()
                time.sleep(self.delay)
            else:
                time.sleep(0.05)  # idle sleep so CPU isn't pegged


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    game = SnakeGame()
    game.run()
