import pygame
import random
import math
import json
import os

# --- Configuración Inicial ---
WIDTH, HEIGHT = 800, 600
FPS = 60
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
GRAY = (100, 100, 100)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
BLUE = (0, 0, 255)
PURPLE = (128, 0, 128)

pygame.init()
pygame.mixer.init()
pygame.joystick.init()

# Inicializar mando de Xbox
joystick = None
if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("WAR JET - Enri701 Edition")
clock = pygame.time.Clock()

# --- Persistencia de Datos ---
def obtener_puntajes():
    archivo = "highscores.json"
    if os.path.exists(archivo):
        try:
            with open(archivo, "r") as f:
                return json.load(f)
        except: return []
    return []

def guardar_puntaje(nombre, puntos):
    archivo = "highscores.json"
    datos = obtener_puntajes()
    datos.append({"nombre": nombre, "puntos": puntos})
    datos = sorted(datos, key=lambda x: x["puntos"], reverse=True)[:5]
    with open(archivo, "w") as f:
        json.dump(datos, f, indent=4)

# --- Carga de Recursos ---
def cargar_img(nombre, color, size):
    try:
        img = pygame.image.load(nombre).convert_alpha()
        return pygame.transform.scale(img, size)
    except:
        s = pygame.Surface(size); s.fill(color); return s

img_player = cargar_img("tanque.png", GREEN, (45, 45))
img_enemy = cargar_img("enemigo.png", RED, (40, 40))

try:
    snd_explosion = pygame.mixer.Sound("explosion.wav")
    snd_disparo = pygame.mixer.Sound("disparo.wav")
except:
    snd_explosion = snd_disparo = None

# --- Clases ---
class Particula(pygame.sprite.Sprite):
    def __init__(self, x, y, color, speed_range=5):
        super().__init__()
        self.image = pygame.Surface((5, 5)); self.image.fill(color)
        self.rect = self.image.get_rect(center=(x, y))
        self.vx = random.uniform(-speed_range, speed_range)
        self.vy = random.uniform(-speed_range, speed_range)
        self.vida = random.randint(40, 80)
    def update(self):
        self.rect.x += self.vx; self.rect.y += self.vy
        self.vida -= 1
        if self.vida <= 0: self.kill()

class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.original_image = img_player
        self.image = self.original_image
        self.rect = self.image.get_rect(center=(WIDTH // 2, HEIGHT - 60))
        self.speed = 5
        self.direccion = "UP"
        self.angulo = 0

    def update(self):
        old_pos = self.rect.copy()
        keys = pygame.key.get_pressed()
        dx, dy = 0, 0
        
        if keys[pygame.K_LEFT] or (joystick and joystick.get_axis(0) < -0.5): 
            dx, self.angulo, self.direccion = -1, 90, "LEFT"
        elif keys[pygame.K_RIGHT] or (joystick and joystick.get_axis(0) > 0.5): 
            dx, self.angulo, self.direccion = 1, -90, "RIGHT"
        elif keys[pygame.K_UP] or (joystick and joystick.get_axis(1) < -0.5): 
            dy, self.angulo, self.direccion = -1, 0, "UP"
        elif keys[pygame.K_DOWN] or (joystick and joystick.get_axis(1) > 0.5): 
            dy, self.angulo, self.direccion = 1, 180, "DOWN"

        self.image = pygame.transform.rotate(self.original_image, self.angulo)
        self.rect = self.image.get_rect(center=self.rect.center)
        self.rect.x += dx * self.speed
        self.rect.y += dy * self.speed
        if self.rect.colliderect(piedra_rect): self.rect = old_pos
        self.rect.clamp_ip(screen.get_rect())

    def shoot(self):
        if snd_disparo: snd_disparo.play()
        b = Bullet(self.rect.centerx, self.rect.centery, self.direccion, YELLOW)
        all_sprites.add(b); bullets.add(b)

class Enemy(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = img_enemy
        self.rect = self.image.get_rect()
        self.spawn_random()
        self.ultimo_cambio = pygame.time.get_ticks()
        self.ultimo_disparo = pygame.time.get_ticks()

    def spawn_random(self):
        self.rect.x = random.randrange(WIDTH - 40)
        self.rect.y = random.randrange(60, HEIGHT - 60)
        if self.rect.colliderect(piedra_rect): self.spawn_random()

    def update(self):
        ahora = pygame.time.get_ticks()
        if ahora - self.ultimo_cambio > random.randint(3000, 6000):
            self.spawn_random(); self.ultimo_cambio = ahora
        if ahora - self.ultimo_disparo > 2000:
            self.disparar(); self.ultimo_disparo = ahora

    def disparar(self):
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy) or 1
        vx, vy = (dx/dist)*6, (dy/dist)*6
        be = EnemyBullet(self.rect.centerx, self.rect.centery, vx, vy)
        all_sprites.add(be); enemy_bullets.add(be)

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, dir, col):
        super().__init__()
        self.image = pygame.Surface((12, 6) if dir in ["LEFT", "RIGHT"] else (6, 12))
        self.image.fill(col)
        self.rect = self.image.get_rect(center=(x, y))
        self.dir, self.speed = dir, 10
    def update(self):
        if self.dir == "UP": self.rect.y -= self.speed
        if self.dir == "DOWN": self.rect.y += self.speed
        if self.dir == "LEFT": self.rect.x -= self.speed
        if self.dir == "RIGHT": self.rect.x += self.speed
        if not screen.get_rect().contains(self.rect) or self.rect.colliderect(piedra_rect): self.kill()

class EnemyBullet(pygame.sprite.Sprite):
    def __init__(self, x, y, vx, vy):
        super().__init__()
        self.image = pygame.Surface((10, 10)); self.image.fill(ORANGE)
        self.rect = self.image.get_rect(center=(x, y))
        self.vx, self.vy = vx, vy
    def update(self):
        self.rect.x += self.vx; self.rect.y += self.vy
        if not screen.get_rect().contains(self.rect) or self.rect.colliderect(piedra_rect): self.kill()

# --- Funciones Auxiliares ---
def texto(txt, size, y, col=WHITE):
    f = pygame.font.SysFont("Arial", size, bold=True)
    s = f.render(txt, True, col)
    r = s.get_rect(center=(WIDTH//2, y)); screen.blit(s, r)

def pantalla_bienvenida():
    puntajes = obtener_puntajes()[:3]
    colores_arcoiris = [RED, ORANGE, YELLOW, GREEN, BLUE, PURPLE]
    indice_color = 0
    
    while True:
        screen.fill(BLACK)
        # Título con colores cambiantes
        color_actual = colores_arcoiris[indice_color]
        indice_color = (indice_color + 1) % len(colores_arcoiris)
        
        texto("BIENVENIDO A WAR JET", 55, 120, color_actual)
        
        # Mostrar High Scores
        texto("MEJORES PUNTAJES:", 25, 250, YELLOW)
        y_score = 290
        if not puntajes:
            texto("Aun no hay records", 20, y_score, WHITE)
        for p in puntajes:
            texto(f"{p['nombre']} - {p['puntos']} Pts", 22, y_score, WHITE)
            y_score += 30
            
        texto("Presiona S o Boton A para comenzar", 20, 480, GREEN)
        
        pygame.display.flip()
        clock.tick(15) # Más lento para que los colores se aprecien
        
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); exit()
            if e.type == pygame.KEYDOWN and e.key == pygame.K_s: return
            if e.type == pygame.JOYBUTTONDOWN and e.button == 0: return

def fuegos_artificiales():
    if snd_explosion: snd_explosion.play()
    for _ in range(150):
        color = random.choice([RED, YELLOW, BLUE, GREEN, WHITE, ORANGE, PURPLE])
        p = Particula(random.randint(100, WIDTH-100), random.randint(100, HEIGHT-100), color, 8)
        all_sprites.add(p)

def pantalla_final(score):
    nombre = ""
    # Activar fuegos artificiales al entrar
    fuegos_artificiales()
    
    while True:
        screen.fill(BLACK)
        all_sprites.update()
        all_sprites.draw(screen)
        
        texto("¡TIEMPO AGOTADO!", 50, 150, YELLOW)
        texto(f"TU PUNTAJE: {score}", 40, 250, WHITE)
        texto(f"ESCRIBE TUS INICIALES: {nombre}", 30, 350, GREEN)
        texto("Presiona ENTER para guardar", 18, 420, GRAY)
        
        pygame.display.flip()
        clock.tick(FPS)
        
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN and len(nombre) > 0:
                    guardar_puntaje(nombre, score)
                    return
                elif e.key == pygame.K_BACKSPACE: nombre = nombre[:-1]
                elif len(nombre) < 3: nombre += e.unicode.upper()

# --- Bucle Principal ---
piedra_rect = pygame.Rect(0, 0, 120, 100); piedra_rect.center = (WIDTH//2, HEIGHT//2)
pantalla_bienvenida()

all_sprites, enemies, bullets, enemy_bullets = pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group(), pygame.sprite.Group()
player = Player(); all_sprites.add(player)
for _ in range(5): e = Enemy(); all_sprites.add(e); enemies.add(e)

score, duracion_ms = 0, 5 * 60 * 1000
inicio = pygame.time.get_ticks()

run = True
while run:
    clock.tick(FPS)
    ahora = pygame.time.get_ticks()
    restante = max(0, (duracion_ms - (ahora - inicio)) // 1000)
    if restante <= 0: run = False

    for event in pygame.event.get():
        if event.type == pygame.QUIT: run = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_s: player.shoot()
            if event.key == pygame.K_b:
                if snd_explosion: snd_explosion.play()
                for en in enemies: 
                    for _ in range(15): all_sprites.add(Particula(en.rect.centerx, en.rect.centery, RED))
                    en.spawn_random()
                score += 15
        if event.type == pygame.JOYBUTTONDOWN:
            if event.button == 0: player.shoot()
            if event.button == 1:
                if snd_explosion: snd_explosion.play()
                for en in enemies: 
                    for _ in range(15): all_sprites.add(Particula(en.rect.centerx, en.rect.centery, ORANGE))
                    en.spawn_random()
                score += 15

    all_sprites.update()
    if pygame.sprite.groupcollide(enemies, bullets, True, True):
        score += 10; e = Enemy(); all_sprites.add(e); enemies.add(e)
    if pygame.sprite.spritecollide(player, enemy_bullets, True):
        score = max(0, score - 5)

    screen.fill(BLACK); pygame.draw.rect(screen, GRAY, piedra_rect)
    all_sprites.draw(screen)
    min, seg = restante // 60, restante % 60
    texto(f"TIEMPO: {min:02d}:{seg:02d} | PUNTOS: {score}", 20, 30, WHITE)
    pygame.display.flip()

pantalla_final(score)
pygame.quit()
