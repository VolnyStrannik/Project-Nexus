import sys
import pygame
from config import AppState, AppContext, WIDTH, HEIGHT
from ui_components import UI
from scanner_gui import DriveSelectorScreen


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.NOFRAME)
    pygame.display.set_caption("Project Nexus")
    clock = pygame.time.Clock()

    ctx = AppContext()
    drive_selector = DriveSelectorScreen()
    running = True

    while running:
        # Сброс флага клика для текущего кадра
        mouse_clicked = False
        mouse_pos = pygame.mouse.get_pos()

        # 1. ОБРАБОТКА СОБЫТИЙ
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Левая кнопка мыши
                    mouse_clicked = True

        # Получаем текущую цветовую палитру стиля
        current_color = UI.STYLES.get(ctx.current_style, (0, 255, 120))

        # Отрендерим базовый глубокий фон для всего приложения
        screen.fill((14, 17, 22))

        # 2. СТЕЙТ-МАШИНА (ЛОГИКА И ОТРИСОВКА ЭКРАНОВ)

        # --- ГЛАВНОЕ МЕНЮ ---
        if ctx.state == AppState.MAIN_MENU:
            # Отрисовка кастомной рамки окна
            pygame.draw.rect(screen, current_color, (0, 0, WIDTH, HEIGHT), 2)

            # Заголовок софта
            title_font = ctx.get_current_font(36)
            title_text = title_font.render("PROJECT NEXUS", True, (240, 245, 250))
            screen.blit(title_text, (50, 50))

            # Кнопки главного меню (целевой стейт для первой кнопки изменен на DRIVE_SELECT)
            menu_buttons = [
                ("Начать скан", AppState.DRIVE_SELECT),
                ("Кастомизация", AppState.CUSTOMIZATION),
                ("Запросить права Администратора", AppState.ADMIN_REQUEST),
                ("Лог прав", AppState.ADMIN_LOG),
                ("Выход", None)
            ]

            start_y = 150
            btn_w, btn_h = 320, 42

            for idx, (text, target_state) in enumerate(menu_buttons):
                btn_rect = pygame.Rect(50, start_y + idx * 55, btn_w, btn_h)
                is_hovered = btn_rect.collidepoint(mouse_pos)

                UI.draw_button(
                    screen, btn_rect, text, ctx.current_style,
                    current_color, is_hovered, ctx.get_current_font(14)
                )

                if is_hovered and mouse_clicked:
                    if text == "Выход":
                        running = False
                    else:
                        ctx.state = target_state

        # --- ЭКРАН ВЫБОРА ДИСКОВ ---
        elif ctx.state == AppState.DRIVE_SELECT:
            # Вызываем отрисовку модального менеджера дисков
            result = drive_selector.draw(
                screen, mouse_pos, mouse_clicked,
                ctx.get_current_font, ctx.current_style, current_color
            )

            if result == "CANCEL":
                ctx.state = AppState.MAIN_MENU
            elif isinstance(result, list):
                # Здесь движок вернул массив выбранных путей (например, ['C:\\'])
                print(f"[SYSTEM] Запуск сканирования для: {result}")

                # Временно сбрасываем в меню, пока не напишем логику сканера
                ctx.state = AppState.MAIN_MENU

        # --- НАСТРОЙКИ СТИЛЯ ---
        elif ctx.state == AppState.CUSTOMIZATION:
            pygame.draw.rect(screen, current_color, (0, 0, WIDTH, HEIGHT), 2)

            title_font = ctx.get_current_font(28)
            title_text = title_font.render("НАСТРОЙКИ ИНТЕРФЕЙСА", True, (240, 245, 250))
            screen.blit(title_text, (50, 50))

            styles_list = list(UI.STYLES.keys())
            start_y = 150
            btn_w, btn_h = 200, 40

            for idx, style_name in enumerate(styles_list):
                btn_rect = pygame.Rect(50, start_y + idx * 55, btn_w, btn_h)
                if style_name == ctx.current_style:
                    pygame.draw.rect(screen, (255, 255, 255), btn_rect.inflate(6, 6), 1)

                is_hovered = btn_rect.collidepoint(mouse_pos)
                UI.draw_button(
                    screen, btn_rect, style_name, ctx.current_style,
                    UI.STYLES[style_name], is_hovered, ctx.get_current_font(14)
                )

                if is_hovered and mouse_clicked:
                    ctx.current_style = style_name

            # Кнопка назад
            back_rect = pygame.Rect(50, HEIGHT - 80, 150, 40)
            is_hovered_back = back_rect.collidepoint(mouse_pos)
            UI.draw_button(
                screen, back_rect, "Назад", ctx.current_style,
                current_color, is_hovered_back, ctx.get_current_font(14)
            )
            if is_hovered_back and mouse_clicked:
                ctx.state = AppState.MAIN_MENU

        # --- ЗАГЛУШКА: ЗАПРОС ПРАВ ---
        elif ctx.state == AppState.ADMIN_REQUEST:
            ctx.state = AppState.MAIN_MENU

        # --- ЗАГЛУШКА: ЛОГ АДМИНКИ ---
        elif ctx.state == AppState.ADMIN_LOG:
            ctx.state = AppState.MAIN_MENU

        # Обновляем экран и держим стабильный FPS
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()