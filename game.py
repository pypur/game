import pygame
import sys
import math
import random
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

# Инициализация Pygame
pygame.init()

# Константы
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

# Цвета
BACKGROUND_COLOR = (0.05, 0.15, 0.1, 1.0)
FOREST_GREEN = (0.13, 0.55, 0.13)
CRYSTAL_BLUE = (0.4, 0.8, 1.0)
CHARACTER_ORANGE = (1.0, 0.65, 0.0)
CHARACTER_GRAY = (0.5, 0.5, 0.5)
CHARACTER_WHITE = (1.0, 1.0, 1.0)
CHARACTER_BLACK = (0.2, 0.2, 0.2)
PLATFORM_COLOR = (0.55, 0.27, 0.07)
DARK_GUARD_COLOR = (0.1, 0.1, 0.2)


class Vector3:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

    def __add__(self, other):
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other):
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def length(self):
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalize(self):
        length = self.length()
        if length > 0:
            return Vector3(self.x / length, self.y / length, self.z / length)
        return Vector3(0, 0, 0)


class Character:
    def __init__(self, name, position, color, abilities):
        self.name = name
        self.position = position
        self.color = color
        self.abilities = abilities
        self.speed = 0.1
        self.jump_power = 0.2
        self.velocity = Vector3(0, 0, 0)
        self.on_ground = False
        self.size = Vector3(0.4, 0.8, 0.4)
        self.rotation_y = 0
        self.rotation_x = 0

        # Способности
        self.is_rolling = False
        self.is_flying = False
        self.is_digging = False
        self.roll_timer = 0
        self.fly_timer = 0
        self.dig_timer = 0

    def move(self, dx, dz, platforms):
        if self.is_rolling and "roll" in self.abilities:
            dx *= 2
            dz *= 2

        # Преобразуем движение относительно направления взгляда
        rad = math.radians(self.rotation_y)
        forward_x = math.sin(rad)
        forward_z = -math.cos(rad)
        right_x = math.sin(rad + math.pi / 2)
        right_z = -math.cos(rad + math.pi / 2)

        move_x = forward_x * dz + right_x * dx
        move_z = forward_z * dz + right_z * dx

        new_x = self.position.x + move_x
        new_z = self.position.z + move_z

        # Проверка столкновений
        collision = False
        for platform in platforms:
            if (abs(new_x - platform.position.x) < (self.size.x + platform.size.x) / 2 and
                    abs(new_z - platform.position.z) < (self.size.z + platform.size.z) / 2 and
                    abs(self.position.y - platform.position.y) < (self.size.y + platform.size.y) / 2):
                collision = True
                break

        if not collision:
            self.position.x = new_x
            self.position.z = new_z

    def jump(self):
        if self.on_ground:
            self.velocity.y = self.jump_power
            self.on_ground = False

    def apply_physics(self, platforms):
        # Гравитация
        if not self.is_flying:
            self.velocity.y -= 0.01

        new_position = self.position + self.velocity

        # Проверка столкновений с платформами
        self.on_ground = False
        for platform in platforms:
            if (abs(new_position.x - platform.position.x) < (self.size.x + platform.size.x) / 2 and
                    abs(new_position.z - platform.position.z) < (self.size.z + platform.size.z) / 2):

                # Столкновение по Y
                if (abs(new_position.y - platform.position.y) < (self.size.y + platform.size.y) / 2):
                    if self.velocity.y > 0:  # Движение вверх
                        new_position.y = platform.position.y - (self.size.y + platform.size.y) / 2
                        self.velocity.y = 0
                    elif self.velocity.y < 0:  # Падение вниз
                        new_position.y = platform.position.y + (self.size.y + platform.size.y) / 2
                        self.velocity.y = 0
                        self.on_ground = True

        self.position = new_position

        # Ограничение мира
        self.position.x = max(-20, min(20, self.position.x))
        self.position.z = max(-20, min(20, self.position.z))

        # Если упал слишком низко
        if self.position.y < -5:
            self.position = Vector3(0, 5, 0)
            self.velocity = Vector3(0, 0, 0)

    def use_ability(self):
        if "wall_jump" in self.abilities and self.name == "chip":
            self.jump_power = 0.25
        elif "roll" in self.abilities and self.name == "tam":
            self.is_rolling = True
            self.roll_timer = 180
        elif "fly" in self.abilities and self.name == "luna":
            self.is_flying = True
            self.fly_timer = 90
            self.velocity.y = 0.15
        elif "dig" in self.abilities and self.name == "bublik":
            self.is_digging = True
            self.dig_timer = 60

    def update_abilities(self):
        if self.roll_timer > 0:
            self.roll_timer -= 1
            if self.roll_timer == 0:
                self.is_rolling = False

        if self.fly_timer > 0:
            self.fly_timer -= 1
            if self.fly_timer == 0:
                self.is_flying = False

        if self.dig_timer > 0:
            self.dig_timer -= 1
            if self.dig_timer == 0:
                self.is_digging = False


class Platform:
    def __init__(self, position, size, color=PLATFORM_COLOR):
        self.position = position
        self.size = size
        self.color = color

    def draw_cube(self):
        vertices = [
            [-0.5, -0.5, 0.5], [0.5, -0.5, 0.5], [0.5, 0.5, 0.5], [-0.5, 0.5, 0.5],
            [-0.5, -0.5, -0.5], [-0.5, 0.5, -0.5], [0.5, 0.5, -0.5], [0.5, -0.5, -0.5],
            [-0.5, 0.5, -0.5], [-0.5, 0.5, 0.5], [0.5, 0.5, 0.5], [0.5, 0.5, -0.5],
            [-0.5, -0.5, -0.5], [0.5, -0.5, -0.5], [0.5, -0.5, 0.5], [-0.5, -0.5, 0.5],
            [0.5, -0.5, -0.5], [0.5, 0.5, -0.5], [0.5, 0.5, 0.5], [0.5, -0.5, 0.5],
            [-0.5, -0.5, -0.5], [-0.5, -0.5, 0.5], [-0.5, 0.5, 0.5], [-0.5, 0.5, -0.5]
        ]

        faces = [
            [0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11],
            [12, 13, 14, 15], [16, 17, 18, 19], [20, 21, 22, 23]
        ]

        glBegin(GL_QUADS)
        for face in faces:
            for vertex in face:
                glVertex3fv(vertices[vertex])
        glEnd()

    def draw(self):
        glPushMatrix()
        glTranslatef(self.position.x, self.position.y, self.position.z)
        glColor3f(*self.color)
        glScale(self.size.x, self.size.y, self.size.z)
        self.draw_cube()
        glPopMatrix()


class CrystalShard:
    def __init__(self, position):
        self.position = position
        self.collected = False
        self.rotation = 0
        self.size = 0.3

    def update(self):
        self.rotation += 2
        if self.rotation >= 360:
            self.rotation = 0

    def draw(self):
        if not self.collected:
            glPushMatrix()
            glTranslatef(self.position.x, self.position.y, self.position.z)
            glRotatef(self.rotation, 0, 1, 0)
            glColor3f(*CRYSTAL_BLUE)

            glBegin(GL_TRIANGLES)
            vertices = [
                (0, self.size, 0), (self.size, 0, 0), (0, 0, self.size),
                (0, self.size, 0), (0, 0, self.size), (-self.size, 0, 0),
                (0, self.size, 0), (-self.size, 0, 0), (0, 0, -self.size),
                (0, self.size, 0), (0, 0, -self.size), (self.size, 0, 0),
                (0, -self.size, 0), (self.size, 0, 0), (0, 0, -self.size),
                (0, -self.size, 0), (0, 0, -self.size), (-self.size, 0, 0),
                (0, -self.size, 0), (-self.size, 0, 0), (0, 0, self.size),
                (0, -self.size, 0), (0, 0, self.size), (self.size, 0, 0),
            ]

            for vertex in vertices:
                glVertex3f(*vertex)
            glEnd()
            glPopMatrix()


class DarkGuard:
    def __init__(self, position, patrol_range):
        self.position = position
        self.patrol_range = patrol_range
        self.start_x = position.x
        self.direction = 1
        self.speed = 0.03
        self.size = Vector3(0.5, 0.7, 0.5)
        self.alert = False
        self.rotation = 0

    def update(self, player_position):
        self.position.x += self.speed * self.direction
        if abs(self.position.x - self.start_x) > self.patrol_range:
            self.direction *= -1

        self.rotation = 180 if self.direction > 0 else 0

        distance_to_player = abs(self.position.x - player_position.x) + abs(self.position.z - player_position.z)
        if distance_to_player < 3:
            self.alert = True
            if player_position.x > self.position.x:
                self.direction = 1
            else:
                self.direction = -1
        else:
            self.alert = False

    def draw_cube(self):
        vertices = [
            [-0.5, -0.5, 0.5], [0.5, -0.5, 0.5], [0.5, 0.5, 0.5], [-0.5, 0.5, 0.5],
            [-0.5, -0.5, -0.5], [-0.5, 0.5, -0.5], [0.5, 0.5, -0.5], [0.5, -0.5, -0.5],
            [-0.5, 0.5, -0.5], [-0.5, 0.5, 0.5], [0.5, 0.5, 0.5], [0.5, 0.5, -0.5],
            [-0.5, -0.5, -0.5], [0.5, -0.5, -0.5], [0.5, -0.5, 0.5], [-0.5, -0.5, 0.5],
            [0.5, -0.5, -0.5], [0.5, 0.5, -0.5], [0.5, 0.5, 0.5], [0.5, -0.5, 0.5],
            [-0.5, -0.5, -0.5], [-0.5, -0.5, 0.5], [-0.5, 0.5, 0.5], [-0.5, 0.5, -0.5]
        ]

        faces = [
            [0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11],
            [12, 13, 14, 15], [16, 17, 18, 19], [20, 21, 22, 23]
        ]

        glBegin(GL_QUADS)
        for face in faces:
            for vertex in face:
                glVertex3fv(vertices[vertex])
        glEnd()

    def draw(self):
        glPushMatrix()
        glTranslatef(self.position.x, self.position.y, self.position.z)
        glRotatef(self.rotation, 0, 1, 0)

        color = DARK_GUARD_COLOR
        if self.alert:
            color = (0.4, 0.2, 0.3)

        glColor3f(*color)
        glScale(self.size.x, self.size.y, self.size.z)
        self.draw_cube()
        glPopMatrix()


class Tree:
    def __init__(self, position, height_variation=1.0):
        self.position = position
        self.height_variation = height_variation

    def draw_cube(self):
        vertices = [
            [-0.5, -0.5, 0.5], [0.5, -0.5, 0.5], [0.5, 0.5, 0.5], [-0.5, 0.5, 0.5],
            [-0.5, -0.5, -0.5], [-0.5, 0.5, -0.5], [0.5, 0.5, -0.5], [0.5, -0.5, -0.5],
            [-0.5, 0.5, -0.5], [-0.5, 0.5, 0.5], [0.5, 0.5, 0.5], [0.5, 0.5, -0.5],
            [-0.5, -0.5, -0.5], [0.5, -0.5, -0.5], [0.5, -0.5, 0.5], [-0.5, -0.5, 0.5],
            [0.5, -0.5, -0.5], [0.5, 0.5, -0.5], [0.5, 0.5, 0.5], [0.5, -0.5, 0.5],
            [-0.5, -0.5, -0.5], [-0.5, -0.5, 0.5], [-0.5, 0.5, 0.5], [-0.5, 0.5, -0.5]
        ]

        faces = [
            [0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11],
            [12, 13, 14, 15], [16, 17, 18, 19], [20, 21, 22, 23]
        ]

        glBegin(GL_QUADS)
        for face in faces:
            for vertex in face:
                glVertex3fv(vertices[vertex])
        glEnd()

    def draw(self):
        glPushMatrix()
        glTranslatef(self.position.x, self.position.y, self.position.z)

        # Ствол
        glColor3f(0.35, 0.17, 0.02)
        glPushMatrix()
        glTranslatef(0, 1 * self.height_variation, 0)
        glScale(0.3, 2 * self.height_variation, 0.3)
        self.draw_cube()
        glPopMatrix()

        # Крона
        glColor3f(*FOREST_GREEN)
        glPushMatrix()
        glTranslatef(0, 2.5 * self.height_variation, 0)
        glScale(1.2 * self.height_variation, 1.2 * self.height_variation, 1.2 * self.height_variation)

        glPushMatrix()
        glTranslatef(0, 0.3, 0)
        glScale(0.8, 0.6, 0.8)
        self.draw_cube()
        glPopMatrix()

        glPushMatrix()
        glTranslatef(0, 0.6, 0)
        glScale(0.6, 0.4, 0.6)
        self.draw_cube()
        glPopMatrix()

        glPopMatrix()
        glPopMatrix()


class TextRenderer:
    def __init__(self):
        self.font = pygame.font.SysFont('Arial', 24)
        self.big_font = pygame.font.SysFont('Arial', 48, bold=True)
        self.title_font = pygame.font.SysFont('Arial', 72, bold=True)

    def render_text_to_texture(self, text, font, color=(255, 255, 255)):
        """Рендерит текст в текстуру и возвращает данные"""
        text_surface = font.render(text, True, color)
        return pygame.image.tostring(text_surface, "RGBA", True), text_surface.get_size()

    def draw_text(self, text, font, color, x, y):
        """Рисует текст на экране"""
        texture_data, (width, height) = self.render_text_to_texture(text, font, color)

        # Сохраняем текущие матрицы
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, SCREEN_WIDTH, SCREEN_HEIGHT, 0, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        # Отключаем 3D функции для 2D рендеринга
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        # Устанавливаем позицию и рисуем пиксели
        glRasterPos2f(x, y)
        glDrawPixels(width, height, GL_RGBA, GL_UNSIGNED_BYTE, texture_data)

        # Восстанавливаем настройки
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_DEPTH_TEST)

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)


class TitleScreen:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.clock = pygame.time.Clock()
        self.running = True
        self.text_renderer = TextRenderer()

    def show_text_screen(self):
        """Показываем текстовый экран с информацией"""
        # Создаем обычное окно Pygame для заглавного экрана
        screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("Хрустальная Роща")

        screen.fill((0, 0, 0))

        # Заголовок
        title_text = self.text_renderer.title_font.render("ХРУСТАЛЬНАЯ РОЩА", True, (100, 200, 255))
        screen.blit(title_text, (self.screen_width // 2 - title_text.get_width() // 2, 100))

        # Описание игры
        descriptions = [
            "Добро пожаловать в волшебный лес, погруженный во тьму!",
            "Соберите все кристаллы, чтобы вернуть свет в рощу!",
            "",
            "Управление:",
            "WASD - движение",
            "Мышь - осмотр вокруг",
            "Пробел - прыжок",
            "Q - использовать способность персонажа",
            "1-4 - переключение между персонажами",
            "ESC - выход",
            "R - перезапуск игры",
            "",
            "Нажмите ЛЮБУЮ КЛАВИШУ для начала игры"
        ]

        y_offset = 200
        for desc in descriptions:
            text = self.text_renderer.font.render(desc, True, (255, 255, 255))
            screen.blit(text, (self.screen_width // 2 - text.get_width() // 2, y_offset))
            y_offset += 30

        pygame.display.flip()

        # Ждем нажатия любой клавиши
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
                    waiting = False
            self.clock.tick(FPS)

    def run(self):
        self.show_text_screen()
        return True


class Game:
    def __init__(self):
        # Создаем основной контекст OpenGL
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), DOUBLEBUF | OPENGL)
        pygame.display.set_caption("Хрустальная Роща - Вид от первого лица")

        # Инициализация OpenGL
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)

        # Настройка освещения для леса
        glLightfv(GL_LIGHT0, GL_POSITION, [10, 15, 10, 1])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.3, 0.3, 0.3, 1])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.7, 0.7, 0.7, 1])
        glLightfv(GL_LIGHT0, GL_SPECULAR, [0.5, 0.5, 0.5, 1])

        glMatrixMode(GL_PROJECTION)
        gluPerspective(60, SCREEN_WIDTH / SCREEN_HEIGHT, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)

        self.clock = pygame.time.Clock()
        self.text_renderer = TextRenderer()

        # Создание персонажей - теперь все персонажи начинают с одной позиции
        start_position = Vector3(0, 2, 0)
        self.characters = {
            "chip": Character("chip", Vector3(start_position.x, start_position.y, start_position.z), CHARACTER_ORANGE,
                              ["wall_jump"]),
            "tam": Character("tam", Vector3(start_position.x, start_position.y, start_position.z), CHARACTER_GRAY,
                             ["roll"]),
            "luna": Character("luna", Vector3(start_position.x, start_position.y, start_position.z), CHARACTER_WHITE,
                              ["fly"]),
            "bublik": Character("bublik", Vector3(start_position.x, start_position.y, start_position.z),
                                CHARACTER_BLACK, ["dig"])
        }

        self.current_character = "chip"
        self.unlocked_characters = {"chip": True, "tam": False, "luna": False, "bublik": False}

        # Создание платформ в лесу
        self.platforms = [
            Platform(Vector3(0, 0, 0), Vector3(40, 0.5, 40)),
            Platform(Vector3(5, 1, 3), Vector3(3, 0.2, 2)),
            Platform(Vector3(-4, 2, 6), Vector3(2, 0.2, 2)),
            Platform(Vector3(8, 3, -5), Vector3(2, 0.2, 3)),
            Platform(Vector3(-6, 4, -2), Vector3(3, 0.2, 2)),
            Platform(Vector3(2, 5, 8), Vector3(2, 0.2, 2)),
            Platform(Vector3(-8, 2, 10), Vector3(4, 0.2, 2)),
        ]

        # Создание кристаллов
        self.crystals = [
            CrystalShard(Vector3(5, 1.5, 3)),
            CrystalShard(Vector3(-4, 2.5, 6)),
            CrystalShard(Vector3(8, 3.5, -5)),
            CrystalShard(Vector3(-6, 4.5, -2)),
            CrystalShard(Vector3(2, 5.5, 8))
        ]

        # Создание стражей
        self.guards = [
            DarkGuard(Vector3(8, 0.7, 5), 3),
            DarkGuard(Vector3(-7, 0.7, -8), 2),
            DarkGuard(Vector3(3, 0.7, -12), 4)
        ]

        # Создание леса
        self.trees = []
        for i in range(50):
            x = random.uniform(-18, 18)
            z = random.uniform(-18, 18)
            if abs(x) > 3 and abs(z) > 3:
                height_var = random.uniform(0.8, 1.5)
                self.trees.append(Tree(Vector3(x, 0, z), height_var))

        self.collected_shards = 0
        self.total_shards = len(self.crystals)
        self.game_state = "playing"

        # Настройка мыши для вида от первого лица
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)

        print("Игра инициализирована. Текущий персонаж: Chip")

    def switch_character(self, character_name):
        """Переключает на указанного персонажа"""
        if character_name in self.unlocked_characters and self.unlocked_characters[character_name]:
            if character_name != self.current_character:
                print(f"Переключение с {self.current_character} на {character_name}")

                # Сохраняем позицию и вращение текущего персонажа
                old_char = self.characters[self.current_character]
                new_char = self.characters[character_name]

                # Копируем позицию и вращение
                new_char.position = Vector3(old_char.position.x, old_char.position.y, old_char.position.z)
                new_char.rotation_y = old_char.rotation_y
                new_char.rotation_x = old_char.rotation_x
                new_char.velocity = Vector3(old_char.velocity.x, old_char.velocity.y, old_char.velocity.z)
                new_char.on_ground = old_char.on_ground

                # Меняем текущего персонажа
                self.current_character = character_name
                print(f"Успешно переключен на {character_name}")
                return True
        else:
            print(f"Персонаж {character_name} еще не открыт!")
        return False

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.characters[self.current_character].jump()
                elif event.key == pygame.K_q:
                    self.characters[self.current_character].use_ability()
                elif event.key == pygame.K_1:
                    self.switch_character("chip")
                elif event.key == pygame.K_2:
                    self.switch_character("tam")
                elif event.key == pygame.K_3:
                    self.switch_character("luna")
                elif event.key == pygame.K_4:
                    self.switch_character("bublik")
                elif event.key == pygame.K_r and self.game_state != "playing":
                    self.__init__()
                elif event.key == pygame.K_ESCAPE:
                    return False
            elif event.type == pygame.MOUSEMOTION:
                current_char = self.characters[self.current_character]
                current_char.rotation_y += event.rel[0] * 0.1
                current_char.rotation_x = max(-80, min(80, current_char.rotation_x - event.rel[1] * 0.1))

        return True

    def update(self):
        if self.game_state != "playing":
            return

        current_char = self.characters[self.current_character]

        keys = pygame.key.get_pressed()
        dx, dz = 0, 0
        if keys[pygame.K_a]:
            dx = -current_char.speed
        if keys[pygame.K_d]:
            dx = current_char.speed
        if keys[pygame.K_w]:
            dz = -current_char.speed
        if keys[pygame.K_s]:
            dz = current_char.speed

        current_char.move(dx, dz, self.platforms)
        current_char.apply_physics(self.platforms)
        current_char.update_abilities()

        for crystal in self.crystals:
            crystal.update()
            if (not crystal.collected and
                    (current_char.position - crystal.position).length() < 1.5):
                crystal.collected = True
                self.collected_shards += 1
                print(f"Собран осколок! Всего: {self.collected_shards}/{self.total_shards}")

                # Открываем персонажей по мере сбора осколков
                if self.collected_shards >= 1 and not self.unlocked_characters["tam"]:
                    self.unlocked_characters["tam"] = True
                    print("Тэм теперь доступен! Нажмите 2 для переключения")
                if self.collected_shards >= 2 and not self.unlocked_characters["luna"]:
                    self.unlocked_characters["luna"] = True
                    print("Луна теперь доступна! Нажмите 3 для переключения")
                if self.collected_shards >= 3 and not self.unlocked_characters["bublik"]:
                    self.unlocked_characters["bublik"] = True
                    print("Бублик теперь доступен! Нажмите 4 для переключения")

        for guard in self.guards:
            guard.update(current_char.position)

            if (current_char.position - guard.position).length() < 1.5:
                self.game_state = "lose"
                print("Игра окончена! Стражи поймали вас.")

        if self.collected_shards >= self.total_shards:
            self.game_state = "win"
            print("Победа! Все осколки собраны!")

    def setup_first_person_camera(self):
        glLoadIdentity()

        current_char = self.characters[self.current_character]

        cam_x = current_char.position.x
        cam_y = current_char.position.y + 0.6
        cam_z = current_char.position.z

        look_x = cam_x + math.sin(math.radians(current_char.rotation_y)) * math.cos(
            math.radians(current_char.rotation_x))
        look_y = cam_y + math.sin(math.radians(current_char.rotation_x))
        look_z = cam_z - math.cos(math.radians(current_char.rotation_y)) * math.cos(
            math.radians(current_char.rotation_x))

        gluLookAt(
            cam_x, cam_y, cam_z,
            look_x, look_y, look_z,
            0, 1, 0
        )

    def draw_3d_scene(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glClearColor(*BACKGROUND_COLOR)
        self.setup_first_person_camera()

        for platform in self.platforms:
            platform.draw()

        for tree in self.trees:
            tree.draw()

        for crystal in self.crystals:
            crystal.draw()

        for guard in self.guards:
            guard.draw()

    def draw_ui(self):
        """Рисует весь пользовательский интерфейс"""
        # Основная информация
        self.text_renderer.draw_text(f"Персонаж: {self.current_character.upper()}",
                                     self.text_renderer.font, (255, 255, 255), 20, 20)
        self.text_renderer.draw_text(f"Осколки: {self.collected_shards}/{self.total_shards}",
                                     self.text_renderer.font, (255, 255, 255), 20, 50)
        self.text_renderer.draw_text("WASD - движение, ПРОБЕЛ - прыжок, Q - способность",
                                     self.text_renderer.font, (200, 200, 200), 20, 80)
        self.text_renderer.draw_text("1-4 - смена персонажа, ESC - выход, R - перезапуск",
                                     self.text_renderer.font, (200, 200, 200), 20, 110)

        # Список персонажей
        y_offset = 150
        for char_name, unlocked in self.unlocked_characters.items():
            status = "✓ ОТКРЫТ" if unlocked else "✗ ЗАКРЫТ"
            color = (0, 255, 0) if unlocked else (255, 0, 0)
            self.text_renderer.draw_text(f"{char_name.upper()}: {status}",
                                         self.text_renderer.font, color, 20, y_offset)
            y_offset += 30

        # Экран победы/поражения
        if self.game_state == "win":
            self.text_renderer.draw_text("ПОБЕДА! ХРУСТАЛЬНАЯ РОЩА СПАСЕНА!",
                                         self.text_renderer.big_font, (0, 255, 0),
                                         SCREEN_WIDTH // 2 - 300, SCREEN_HEIGHT // 2 - 50)
            self.text_renderer.draw_text("Нажмите R для перезапуска",
                                         self.text_renderer.font, (255, 255, 255),
                                         SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 + 20)

        elif self.game_state == "lose":
            self.text_renderer.draw_text("СТРАЖИ ПОЙМАЛИ ВАС!",
                                         self.text_renderer.big_font, (255, 0, 0),
                                         SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 - 50)
            self.text_renderer.draw_text("Нажмите R для перезапуска",
                                         self.text_renderer.font, (255, 255, 255),
                                         SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 + 20)

    def draw(self):
        self.draw_3d_scene()
        self.draw_ui()
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)


if __name__ == "__main__":
    print("Добро пожаловать в Хрустальную Рощу!")
    print("Вы находитесь в волшебном лесу, погруженном во тьму.")
    print("Соберите все кристаллы, чтобы вернуть свет в рощу!")
    print("\nУправление:")
    print("WASD - движение")
    print("Мышь - осмотр вокруг")
    print("Пробел - прыжок")
    print("Q - использовать способность персонажа")
    print("1-4 - переключение между персонажами")
    print("ESC - выход")
    print("R - перезапуск игры")

    # Показываем заглавный экран
    title_screen = TitleScreen(SCREEN_WIDTH, SCREEN_HEIGHT)
    title_screen.run()

    # Запускаем основную игру
    game = Game()
    game.run()

    pygame.quit()
    sys.exit()