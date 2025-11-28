# snake_with_db_fixed.py
import pygame
import sys
import json
import time
import random
from db import get_cursor, create_tables

pygame.init()

SCREEN = pygame.display.set_mode((600, 400))
pygame.display.set_caption("Snake with DB save (press P to save/pause)")
FONT = pygame.font.SysFont(None, 24)
CLOCK = pygame.time.Clock()

# Define levels - example; real levels should change walls/speed, etc.
LEVELS = {
    'easy': {'speed': 8, 'walls': []},
    'medium': {'speed': 12, 'walls': []},
    'hard': {'speed': 18, 'walls': []}
}

def get_or_create_user(username):
    with get_cursor(commit=True) as (conn, cur):
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        row = cur.fetchone()
        if row:
            user_id = row[0]  # tuple-дан id алу
            cur.execute(
                "SELECT level, score FROM user_score WHERE user_id = %s ORDER BY saved_at DESC LIMIT 1",
                (user_id,)
            )
            last = cur.fetchone()
            return row, last
        else:
            cur.execute("INSERT INTO users (username) VALUES (%s) RETURNING *", (username,))
            row = cur.fetchone()
            return row, None

def save_game_state(user_id, score, level_name, state_dict):
    with get_cursor(commit=True) as (conn, cur):
        cur.execute("""
            INSERT INTO user_score (user_id, score, level, game_state)
            VALUES (%s, %s, %s, %s)
        """, (user_id, score, level_name, json.dumps(state_dict)))

def draw_text(surf, text, x, y):
    img = FONT.render(text, True, (255,255,255))
    surf.blit(img, (x,y))

def run_game(username):
    # Ensure tables exist
    create_tables()

    user, last_score = get_or_create_user(username)
    user_id = user[0]  # tuple-дан id алу
    if last_score:
        print(f"Welcome back {username}. Last saved level: {last_score[0]}, score: {last_score[1]}")
        cur_level = last_score[0]
        score = last_score[1]
    else:
        print(f"New user {username}. Default level: easy")
        cur_level = 'easy'
        score = 0

    level_conf = LEVELS.get(cur_level, LEVELS['easy'])
    speed = level_conf['speed']

    # Basic snake state
    snake = [(100,100), (80,100), (60,100)]
    direction = (20,0)

    # Random food position not on snake
    food = (random.randint(0, 29) * 20, random.randint(0, 19) * 20)
    while food in snake:
        food = (random.randint(0, 29) * 20, random.randint(0, 19) * 20)

    paused = False

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    paused = not paused
                    state = {
                        'snake': snake,
                        'direction': direction,
                        'food': food,
                        'time': time.time()
                    }
                    save_game_state(user_id, score, cur_level, state)
                    print(f"Game {'paused' if paused else 'resumed'}. Saved score {score}.")
                elif event.key == pygame.K_UP and direction != (0, 20):
                    direction = (0, -20)
                elif event.key == pygame.K_DOWN and direction != (0, -20):
                    direction = (0, 20)
                elif event.key == pygame.K_LEFT and direction != (20, 0):
                    direction = (-20, 0)
                elif event.key == pygame.K_RIGHT and direction != (-20, 0):
                    direction = (20, 0)

        if not paused:
            head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
            snake.insert(0, head)

            # Check if snake eats food
            if head == food:
                score += 1
                # Random new food position, not on snake
                food = (random.randint(0, 29) * 20, random.randint(0, 19) * 20)
                while food in snake:
                    food = (random.randint(0, 29) * 20, random.randint(0, 19) * 20)
            else:
                snake.pop()

            # Collision with walls
            if head[0] < 0 or head[0] >= 600 or head[1] < 0 or head[1] >= 400 or head in snake[1:]:
                print("Game over! Saving final state.")
                state = {'snake': snake, 'direction': direction, 'food': food}
                save_game_state(user_id, score, cur_level, state)
                return

        SCREEN.fill((0,0,0))
        # Draw snake
        for seg in snake:
            pygame.draw.rect(SCREEN, (0,255,0), pygame.Rect(seg[0], seg[1], 18, 18))
        # Draw food
        pygame.draw.rect(SCREEN, (255,0,0), pygame.Rect(food[0], food[1], 18, 18))

        draw_text(SCREEN, f"User: {username}  Score: {score}  Level: {cur_level}  (P=Pause+Save)", 5, 5)
        pygame.display.flip()
        CLOCK.tick(speed)

if __name__ == "__main__":
    username = input("Enter username: ").strip()
    if not username:
        print("Username required.")
        sys.exit(1)
    run_game(username)
