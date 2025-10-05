import time
import os
import random
try:
    import msvcrt
except ImportError:
    import sys
    import tty
    import termios
import threading

# 게임 보드 크기
BOARD_WIDTH = 10
BOARD_HEIGHT = 20

# 테트로미노 모양
SHAPES = [
    [[1, 1, 1, 1]],  # I
    [[1, 1], [1, 1]],  # O
    [[0, 1, 0], [1, 1, 1]],  # T
    [[1, 0, 0], [1, 1, 1]],  # L
    [[0, 0, 1], [1, 1, 1]],  # J
    [[0, 1, 1], [1, 1, 0]],  # S
    [[1, 1, 0], [0, 1, 1]]   # Z
]

def clear_screen():
    """화면을 지웁니다."""
    os.system('cls' if os.name == 'nt' else 'clear')

def getch():
    """키 입력을 즉시 반환합니다."""
    if os.name == 'nt':
        return msvcrt.getch().decode('utf-8')

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(sys.stdin.fileno())
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return ch

# --- Globals and Thread for Input ---
input_char = None
stop_thread = False

def key_capture_thread():
    """백그라운드에서 키 입력을 지속적으로 캡처하는 스레드 함수."""
    global input_char, stop_thread
    while not stop_thread:
        try:
            input_char = getch()
        except:
            # 메인 스레드가 stdin을 닫을 때 발생할 수 있습니다.
            break
# ------------------------------------

def create_board():
    """빈 게임 보드를 생성합니다."""
    return [[0 for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]

def check_collision(board, piece, piece_x, piece_y):
    """조각이 보드 경계를 벗어나거나 다른 조각과 충돌하는지 확인합니다."""
    for y, row in enumerate(piece):
        for x, cell in enumerate(row):
            if cell:
                # 경계 확인
                if not (0 <= piece_x + x < BOARD_WIDTH and 0 <= piece_y + y < BOARD_HEIGHT):
                    return True
                # 보드에 고정된 조각과 충돌 확인
                if board[piece_y + y][piece_x + x]:
                    return True
    return False

def lock_piece(board, piece, piece_x, piece_y):
    """조각을 보드에 고정시킵니다."""
    for y, row in enumerate(piece):
        for x, cell in enumerate(row):
            if cell:
                board[piece_y + y][piece_x + x] = 1

def remove_completed_lines(board):
    """완성된 줄을 제거하고, 위의 줄들을 아래로 내리고, 제거된 줄 수를 반환합니다."""
    lines_cleared = 0
    new_board = [row for row in board if not all(row)]
    lines_cleared = BOARD_HEIGHT - len(new_board)

    for _ in range(lines_cleared):
        new_board.insert(0, [0 for _ in range(BOARD_WIDTH)])

    return new_board, lines_cleared

def rotate_piece(piece):
    """조각을 시계 방향으로 90도 회전합니다."""
    return [list(row) for row in zip(*piece[::-1])]

def draw_board(board, piece, piece_x, piece_y, score):
    """게임 보드를 그리고 점수를 표시합니다."""
    clear_screen()
    # 현재 조각을 그리기 위해 임시 보드 생성
    temp_board = [row[:] for row in board]
    for y, row in enumerate(piece):
        for x, cell in enumerate(row):
            if cell:
                if 0 <= piece_y + y < BOARD_HEIGHT and 0 <= piece_x + x < BOARD_WIDTH:
                    temp_board[piece_y + y][piece_x + x] = 1

    for row in temp_board:
        print("".join(["■ " if cell else "  " for cell in row]))
    print(f"\n점수: {score}")
    print("조작: W (회전), A (왼쪽), S (아래), D (오른쪽), Q (종료)")

def new_piece():
    """새로운 무작위 테트로미노를 생성합니다."""
    return random.choice(SHAPES)

def main():
    """게임의 메인 함수입니다."""
    global stop_thread, input_char
    board = create_board()
    game_over = False
    score = 0

    # 입력 스레드 시작
    input_thread = threading.Thread(target=key_capture_thread, daemon=True)
    input_thread.start()

    current_piece = new_piece()
    piece_x = BOARD_WIDTH // 2 - len(current_piece[0]) // 2
    piece_y = 0

    fall_speed = 0.8  # 초당 단계
    last_fall_time = time.time()

    while not game_over:

        # --- 사용자 입력 처리 ---
        if input_char:
            key = input_char
            input_char = None # 입력 소모

            if key in ('a', 'A'): # 왼쪽으로 이동
                if not check_collision(board, current_piece, piece_x - 1, piece_y):
                    piece_x -= 1
            elif key in ('d', 'D'): # 오른쪽으로 이동
                if not check_collision(board, current_piece, piece_x + 1, piece_y):
                    piece_x += 1
            elif key in ('s', 'S'): # 아래로 이동 (소프트 드롭)
                if not check_collision(board, current_piece, piece_x, piece_y + 1):
                    piece_y += 1
                last_fall_time = time.time() # 수동 하강 시 낙하 타이머 재설정
            elif key in ('w', 'W'): # 회전
                rotated_piece = rotate_piece(current_piece)
                if not check_collision(board, rotated_piece, piece_x, piece_y):
                    current_piece = rotated_piece
            elif key in ('q', 'Q'): # 종료
                game_over = True

        # --- 자동 낙하 로직 ---
        if time.time() - last_fall_time > fall_speed:
            piece_y += 1
            last_fall_time = time.time()

        # --- 충돌, 잠금 및 새 조각 ---
        if check_collision(board, current_piece, piece_x, piece_y):
            # 충돌을 일으킨 이동 되돌리기
            piece_y -= 1
            # 조각 잠금
            lock_piece(board, current_piece, piece_x, piece_y)

            # 완성된 줄 제거 및 점수 획득
            board, lines_cleared = remove_completed_lines(board)
            if lines_cleared > 0:
                score += lines_cleared * 100 # 한 줄당 100점

            # 새 조각 가져오기
            current_piece = new_piece()
            piece_x = BOARD_WIDTH // 2 - len(current_piece[0]) // 2
            piece_y = 0

            # 새 조각이 즉시 충돌하면 게임 오버
            if check_collision(board, current_piece, piece_x, piece_y):
                game_over = True

        draw_board(board, current_piece, piece_x, piece_y, score)
        time.sleep(0.05) # 게임 루프 새로고침 속도

    stop_thread = True
    clear_screen()
    print("게임 오버!")
    print(f"최종 점수: {score}")
    # 최종 보드 상태 다시 그리기
    final_board_view = [row[:] for row in board]
    for row in final_board_view:
        print("".join(["■ " if cell else "  " for cell in row]))

if __name__ == "__main__":
    main()