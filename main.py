# ---------------------------------------------------------
# bibliotecas
import pgzrun
from pygame import Rect
import math

# ---------------------------------------------------------
# dimensões e definição de tamanho do tile
WIDTH = 640
HEIGHT = 640
TILE = 64

# ---------------------------------------------------------
# ASCII do mapa

maps = [
    [  # Level 1
        "........C.",
        "........-.",
        "......K...",
        ".....--..U",
        ".........D",
        ".P.GG.E.GG",
        "GGGGGGGGGG",
        "__________",
        "..........",
        "..........",
    ],
    [  # Level 2
        "..U.....C.",
        "..D.....-.",
        "..-..-....",
        ".......--.",
        ".........K",
        ".P.G..E..G",
        "GGGGGGGGGG",
        "__________",
        "..........",
        "..........",
    ]
]

currentLevel = 0       # índice do nível atual
actualMap = maps[0]       # mapa em uso

# ---------------------------------------------------------
# configurações
TILE_MAP_FIX = 40                  # ajuste do mapa
PLAYER_COLLIDER_HEIGHT = 70        # altura da hitbox (px)
PLAYER_MARGIN_X = 3                # margem horizontal da hitbox (px)
COLLIDER_BRIDGE_THICKNESS = 5      # espessura em px da ponte ("-")
STEP_SIZE = 2                      # sub-step em pixels (quanto menor, menor tunneling)
GRAVITY = 5                        # aceleração (px / frame^2)
JUMP_FORCE = -36                   # força do pulo (px / frame) — você pode ajustar
MAX_FALL_SPEED = 400               # limite de queda (segurança)  
PLAYER_HURT_COOLDOWN_TIME = 30     # 30 frames ~ 0.5s se estiver rodando 60fps
PLAYER_MAX_LIFE = 3                # maximo de vidas do jogador

# ---------------------------------------------------------
# setup inicial do jogo
activeScene = "menu"

playHover = False
quitHover = False
volumeHover = False
isHoldingKey = False
doorIsOpen = False
songIsPlaying = True

colliders = []

sounds.song.set_volume(0.1)
sounds.sfx_coin.set_volume(0.1)
sounds.sfx_hurt.set_volume(0.1)
sounds.sfx_select.set_volume(0.1)

# ---------------------------------------------------------
# botões
playButton = Actor("button_inactive", (WIDTH // 2, HEIGHT // 2 - 50))
quitButton = Actor("button_inactive", (WIDTH // 2, HEIGHT // 2 + 50))
volumeButton = Actor("button_inactive", (WIDTH // 2, HEIGHT // 2 + 250))
restartButton = Actor("button_inactive", (WIDTH // 2, HEIGHT // 2 - 50))

# ---------------------------------------------------------
# sprites
player = Actor("char_idle")

coins = []
keys = []
enemies = []
doors = [] 
door_top = None
door_base = None

# ---------------------------------------------------------
# variaveis do jogador
player_px = 0
player_py_feet = 0
playerLife = PLAYER_MAX_LIFE
playerIsHurt = False
vel_y = 0 

playerLeftLimit = 0
playerHurtCooldown = 0
points = 0
playerRightLimit = WIDTH

# ---------------------------------------------------------
# animação 
frame = 0
frame_delay = 0
current_anim = "idle"

animations = {
    "idle": ["char_idle"],
    "idle-left": ["char_idle_left"],
    "walk": ["char_walk1", "char_walk2"],
    "walk-left": ["char_walk_left1", "char_walk_left2"],
    "hurt": ["char_ouch"],
    "hurt-left": ["char_ouch_left"]
}

enemyAnimations = {
    "walk": ["slime_spike_walk_a", "slime_spike_walk_b"],
    "walk-left": ["slime_spike_walk_a_left", "slime_spike_walk_b_left"]
}

# ---------------------------------------------------------
# construtor de collider
def buildColliders():
    global colliders
    colliders = []
    for tileY, line in enumerate(actualMap):
        for tileX, char in enumerate(line):
            px = tileX * TILE + TILE_MAP_FIX
            py = tileY * TILE
            if char == "G" or char == "_": 
                colliders.append(Rect(px, py, 
                                      TILE - 2 * TILE_MAP_FIX, TILE))
            elif char == "-":
                colliders.append(Rect(px, py, 
                                      TILE - 2 * TILE_MAP_FIX, COLLIDER_BRIDGE_THICKNESS))

def fixFloor():
    for tileY, line in enumerate(actualMap):
        for tileX, char in enumerate(line):
            if char == "P":
                px = tileX * TILE + TILE/2
                py_feet = tileY * TILE + TILE 
                return (px, py_feet)
            
    # fallback
    return (TILE/2, TILE)

# ---------------------------------------------------------
# collider do personagem
def playerRect(px, py_feet):
    width = max(8, player.width - 2 * PLAYER_MARGIN_X)
    height = PLAYER_COLLIDER_HEIGHT
    left = px - width / 2
    top = py_feet - height
    return Rect(int(left), int(top), 
                int(width), int(height))

# collider dos inimigos
def enemyRect():
    return Rect(int(enemy.x - enemy.width // 2), 
                int(enemy.y - enemy.height // 2),
                int(enemy.width), int(enemy.height))

# ---------------------------------------------------------
# movimentação do jogador
def playerMovement(dx, dy):
    global player_px, player_py_feet

    remaining_dx = dx
    remaining_dy = dy
    steps = max(1, math.ceil(max(abs(dx), abs(dy)) / STEP_SIZE))

    onGroundNow = False

    for i in range(steps):
        step_dx = remaining_dx / (steps - i)
        step_dy = remaining_dy / (steps - i)

        # movimentação horizontal
        if step_dx != 0:
            new_px = player_px + step_dx
            r_h = playerRect(new_px, player_py_feet)
            hit_h = next((b for b in colliders if r_h.colliderect(b)), None)
            if hit_h:
                if step_dx > 0: # player indo para esquerda
                    player_px = hit_h.left - (r_h.width / 2)
                else:           # player indo para direita
                    player_px = hit_h.right + (r_h.width / 2)
                remaining_dx = 0
            else:
                player_px = new_px
                remaining_dx -= step_dx

        # movimentação vertical
        if step_dy != 0:
            new_py = player_py_feet + step_dy
            r_v = playerRect(player_px, new_py)
            hit_v = next((b for b in colliders if r_v.colliderect(b)), None)
            if hit_v:
                if step_dy > 0: # player caindo
                    player_py_feet = hit_v.top
                    onGroundNow = True
                else:           # player pulando
                    player_py_feet = hit_v.bottom + r_v.height
                remaining_dy = 0
            else:
                player_py_feet = new_py
                remaining_dy -= step_dy

    return onGroundNow

# movimentação dos inimigos
def enemiesMoviment():
    for enemy in enemies:
        # movimento horizontal
        enemy.x += enemy.vx

        # verifica colisão
        grid_x = int(enemy.x // TILE)
        grid_y = int(enemy.y // TILE)

        if grid_x < 0 or grid_x >= len(actualMap[0]) or actualMap[grid_y][grid_x] == "G":
            enemy.vx *= -1  # inverter direção
            enemy.x += enemy.vx  # corrige posição 

        # define a animação com base na direção
        enemy.current_anim = "walk" if enemy.vx < 0 else "walk-left"

        # chama animação
        animateEnemy(enemy)

# ---------------------------------------------------------
# start
def startGame(level):
    global points, playerLife, player_px, player_py_feet, currentLevel
    global playHover, quitHover, isHoldingKey, doorIsOpen
    global actualMap, activeScene, colliders, coins, keys, enemies, doors

    # reset
    currentLevel = level
    points = 0
    playerLife = PLAYER_MAX_LIFE
    playHover = False
    quitHover = False
    isHoldingKey = False
    doorIsOpen = False

    colliders.clear()
    coins.clear()
    keys.clear()
    enemies.clear()
    doors.clear()

    player_px, player_py_feet = fixFloor()

    # define o mapa atual
    actualMap = [line[:] for line in maps[level]]  # cópia independente

    # constrói colliders e objetos
    buildColliders()
    spawnObjects()

    # ativa o jogo
    activeScene = "game"

def draw():
    global activeScene
    screen.clear()
    screen.fill((30,30,50))

    if activeScene == "menu":
        # background e titulo
        screen.draw.text("As Aventuras de Etêzinho", 
                         center=(WIDTH//2, 100), fontsize=30, color="white")
        
        # botão jogar
        playButton.image = "button_active" if playHover else "button_inactive"
        playButton.draw()
        screen.draw.text("JOGAR", center=(playButton.x, playButton.y), 
                         fontsize=14, color="black")

        # botão sair
        quitButton.image = "button_active" if quitHover else "button_inactive"
        quitButton.draw()
        screen.draw.text("SAIR", center=(quitButton.x, quitButton.y), 
                         fontsize=14, color="black")
        
        # botão volume
        volumeButton.image = "button_active" if volumeHover else "button_inactive"
        volumeButton.draw()
        if songIsPlaying:
            screen.draw.text("DESLIGAR MÚSICA", center=(volumeButton.x, volumeButton.y), 
                            fontsize=14, color="black")
        else:
            screen.draw.text("LIGAR MÚSICA", center=(volumeButton.x, volumeButton.y), 
                            fontsize=14, color="black")

    elif activeScene == "game":
        drawMap(actualMap)
        player.x = player_px
        player.y = player_py_feet - (player.height / 2)
        player.draw()
        for k in keys: k.draw()
        for d in doors: d.draw()
        for e in enemies: e.draw()
        for c in coins: c.draw()
        screen.draw.text("Use A/D para se mover e ESPAÇO para pular",
                     center=(WIDTH//2, 576), fontsize=14, color="white")
        screen.draw.text("Vidas: " + str(playerLife), center=(64, 480), 
                         fontsize=22, color="white")
        screen.draw.text("Points: " + str(points), center=(192, 480), 
                         fontsize=22, color="white")
        
        if playerLife <= 0:
            activeScene = "gameOver"
        
    elif activeScene == "gameOver":
        screen.draw.text("Você perdeu!", 
                    center=(WIDTH//2, 100), fontsize=30, color="white")
        screen.draw.text("Pontuação:" + str(points), 
                    center=(WIDTH//2, 180), fontsize=22, color="white")
         
        # botão tentar novamente
        restartButton.image = "button_active" if playHover else "button_inactive"
        restartButton.draw()
        screen.draw.text("TENTAR DE NOVO", center=(restartButton.x, restartButton.y), 
                         fontsize=14, color="black")
        
        # botão sair
        quitButton.image = "button_active" if quitHover else "button_inactive"
        quitButton.draw()
        screen.draw.text("SAIR", center=(quitButton.x, quitButton.y), 
                         fontsize=14, color="black")
    
    elif activeScene == "endGame":
        screen.draw.text("Você venceu, parabéns!", 
                    center=(WIDTH//2, 100), fontsize=30, color="white")
        screen.draw.text("Pontuação:" + str(points), 
                    center=(WIDTH//2, 180), fontsize=22, color="white")
        
        # botão tentar novamente
        restartButton.image = "button_active" if playHover else "button_inactive"
        restartButton.draw()
        screen.draw.text("Jogar Novamente", center=(restartButton.x, restartButton.y), 
                         fontsize=14, color="black")
        
        # botão sair
        quitButton.image = "button_active" if quitHover else "button_inactive"
        quitButton.draw()
        screen.draw.text("SAIR", center=(quitButton.x, quitButton.y), 
                         fontsize=14, color="black")

sounds.song.play() 
# instanciar objetos
def spawnObjects():
    global door_base, door_top
    for tileY, line in enumerate(actualMap):
        for tileX, char in enumerate(line):
            if char == "C":                 # moedas
                coin = Actor("coin_gold")
                coin.pos = (tileX * TILE + TILE/2, tileY * TILE + TILE/2)
                coins.append(coin)
            elif char == "K":               # chaves
                key = Actor("key_yellow")
                key.pos = (tileX * TILE + TILE/2, tileY * TILE + TILE/2)
                keys.append(key)
            elif char == "E":               # inimigos
                enemy = Actor("slime_spike_rest")
                enemy.pos = (tileX * TILE + TILE/2, tileY * TILE + TILE/2)
                enemy.vx = 2
                enemy.current_anim = "walk"
                enemy.frame = 0
                enemy.frame_delay = 0
                enemies.append(enemy)
            elif char == "U":               # topo porta
                door_top = Actor("door_closed_top")
                door_top.pos = (tileX * TILE + TILE/2, tileY * TILE + TILE/2)
                doors.append(door_top)
            elif char == "D":               # base porta
                door_base = Actor("door_closed")
                door_base.pos = (tileX * TILE + TILE/2, tileY * TILE + TILE/2)
                doors.append(door_base)

# desenhar mapa de acordo com o ASCII
def drawMap(level):
    for tileY, line in enumerate(level):
        for tileX, char in enumerate(line):
            px = tileX * TILE
            py = tileY * TILE
            if char == "G":
                screen.blit("terrain_grass_block", (px, py))
            elif char == "-":
                screen.blit("bridge", (px, py))             

# ---------------------------------------------------------
# detalhes e funções UI
def on_mouse_move(pos):
    global playHover, quitHover, volumeHover
    playHover = playButton.collidepoint(pos)
    quitHover = quitButton.collidepoint(pos)
    volumeHover = volumeHover = volumeButton.collidepoint(pos)

def on_mouse_down(pos):
    global activeScene, playerLife, player_px, player_py_feet, songIsPlaying
    if activeScene == "menu":
        if playButton.collidepoint(pos):
            startGame(0)
            sounds.sfx_select.play()
        elif quitButton.collidepoint(pos):
            sounds.sfx_select.play()
            exit()
        elif volumeButton.collidepoint(pos):
            if songIsPlaying:
                sounds.sfx_select.play()
                sounds.song.stop()
                songIsPlaying = False
            else:
                sounds.sfx_select.play()
                sounds.song.play()
                songIsPlaying = True

    if activeScene == "gameOver" or activeScene == "endGame":
        if restartButton.collidepoint(pos):
            sounds.sfx_select.play()
            startGame(0)
        elif quitButton.collidepoint(pos):
            sounds.sfx_select.play()
            exit()

# ---------------------------------------------------------
# sistema de animação
def animatePlayer():
    global frame, frame_delay, current_anim
    frame_delay += 1
    if frame_delay >= 8:
        frame_delay = 0
        frame = (frame + 1) % len(animations[current_anim])
        player.image = animations[current_anim][frame]

def animateEnemy(enemy):
    enemy.frame_delay += 1
    if enemy.frame_delay >= 8:  # troca de frame a cada 8 updates
        enemy.frame_delay = 0
        enemy.frame = (enemy.frame + 1) % len(enemyAnimations[enemy.current_anim])
        enemy.image = enemyAnimations[enemy.current_anim][enemy.frame]

# ---------------------------------------------------------
# loop core
def update():
    global vel_y, current_anim, onGround
    if activeScene != "game":
        return

    speed = 4
    dx = 0

    # leitura de input
    if keyboard.a and player_px > playerLeftLimit:
        dx -= speed
    if keyboard.d and player_px < playerRightLimit:
        dx += speed

    # gravidade
    vel_y = min(vel_y + GRAVITY, MAX_FALL_SPEED)

    # pulo (apenas se tocando o chão)
    if keyboard.space:
        if playerOnGround():
            vel_y = JUMP_FORCE

    # envio de inputs
    onGround = playerMovement(dx, vel_y)
    if onGround:
        vel_y = 0

    # animação
    moving = dx != 0
    if moving:
        current_anim = "walk-left" if keyboard.a else "walk"
    elif playerIsHurt:
        current_anim = "hurt-left" if "left" in current_anim else "hurt"
    else:
        current_anim = "idle-left" if "left" in current_anim else "idle"
    
    enemyCollision()
    collectCheck()
    doorCheck()
    enemiesMoviment()
    animatePlayer()

# ---------------------------------------------------------
# verifica se está no chão
def playerOnGround():
    r = playerRect(player_px, player_py_feet + 3)  
    return any(r.colliderect(b) for b in colliders)

# verifica se a porta está aberta
def doorCheck():
    global isHoldingKey, doorIsOpen, door_base, door_top, activeScene
    for door in doors:
        if player.colliderect(door):
            if isHoldingKey:
                if door_top:
                    door_top.image = "door_open_top"
                if door_base:
                    door_base.image = "door_open"
                doorIsOpen = True
        if player.colliderect(door) and doorIsOpen:
            nextLevel = currentLevel + 1
            if nextLevel < len(maps):
                startGame(nextLevel)
            else:
                activeScene = "endGame"

# verifica moedas coletados
def collectCheck():
    global points, isHoldingKey
    
# verifica moedas coletadas
    for coin in coins[:]:
        if player.colliderect(coin):
            points += 10
            sounds.sfx_coin.play()
            coins.remove(coin)

            grid_x = int(coin.x // TILE)
            grid_y = int(coin.y // TILE)
            actualMap[grid_y] = (
                actualMap[grid_y][:grid_x] + "." 
                + actualMap[grid_y][grid_x + 1:]
            )

# verifica chaves coletadas
    for key in keys[:]:
        if player.colliderect(key):
            isHoldingKey = True
            sounds.sfx_coin.play()
            keys.remove(key)

            grid_x = int(key.x // TILE)
            grid_y = int(key.y // TILE)
            actualMap[grid_y] = (
                actualMap[grid_y][:grid_x] + "." 
                + actualMap[grid_y][grid_x + 1:]
            )

# verifica contato com inimigos
def enemyCollision():
    global playerLife, playerIsHurt, playerHurtCooldown

    if playerHurtCooldown > 0: # impede loop de dano
        playerHurtCooldown -= 1
        playerIsHurt = False
        return
    
    for enemy in enemies:
        if player.colliderect(enemy):
            playerLife -= 1
            playerIsHurt = True
            sounds.sfx_hurt.play()
            playerHurtCooldown = PLAYER_HURT_COOLDOWN_TIME

# ---------------------------------------------------------
# run
pgzrun.go()
