import pygame


def draw_welcome(screen, cfg):
    """Welcome screen - title, instructions, press SPACE to begin."""
    W, H = screen.get_size()
    screen.fill((20, 20, 30))

    title_font = pygame.font.Font(None, 72)
    subtitle_font = pygame.font.Font(None, 32)
    small_font = pygame.font.Font(None, 24)

    title_surf = title_font.render(cfg['app']['title'], True, (255, 255, 255))
    screen.blit(title_surf, title_surf.get_rect(center=(W // 2, H // 3)))

    subtitle_surf = subtitle_font.render("Attention Screening Tool", True, (180, 180, 200))
    screen.blit(subtitle_surf, subtitle_surf.get_rect(center=(W // 2, H // 3 + 60)))

    disclaimer_surf = small_font.render(
        "This is a screening tool, not a clinical diagnosis.", True, (150, 150, 150))
    screen.blit(disclaimer_surf, disclaimer_surf.get_rect(center=(W // 2, H // 2 + 40)))

    prompt_surf = subtitle_font.render("Press SPACE to begin", True, (100, 220, 150))
    screen.blit(prompt_surf, prompt_surf.get_rect(center=(W // 2, H * 3 // 4)))


def draw_instructions(screen, task_name, text):
    """Per-task instruction card shown before each task starts."""
    W, H = screen.get_size()
    screen.fill((20, 20, 30))

    title_font = pygame.font.Font(None, 48)
    body_font = pygame.font.Font(None, 28)

    title_surf = title_font.render(task_name, True, (255, 255, 255))
    screen.blit(title_surf, title_surf.get_rect(center=(W // 2, H // 3)))

    line_surf = body_font.render(text, True, (200, 200, 200))
    screen.blit(line_surf, line_surf.get_rect(center=(W // 2, H // 3 + 60)))

    prompt_surf = body_font.render("Press SPACE to begin", True, (100, 220, 150))
    screen.blit(prompt_surf, prompt_surf.get_rect(center=(W // 2, H * 3 // 4)))


def draw_calibration_point(screen, x, y, progress):
    """Reusable calibration dot - fills as user fixates."""
    outer_radius = 20
    inner_radius = int(outer_radius * progress)
    pygame.draw.circle(screen, (100, 100, 100), (x, y), outer_radius)
    pygame.draw.circle(screen, (0, 200, 100), (x, y), inner_radius)
    pygame.draw.circle(screen, (255, 255, 255), (x, y), outer_radius, 2)


def draw_results(screen, risk_score):
    """Score gauge, per-feature breakdown, category description."""
    W, H = screen.get_size()
    screen.fill((20, 20, 30))

    title_font = pygame.font.Font(None, 48)
    score_font = pygame.font.Font(None, 80)
    label_font = pygame.font.Font(None, 28)
    small_font = pygame.font.Font(None, 22)

    title_surf = title_font.render("Your Results", True, (255, 255, 255))
    screen.blit(title_surf, title_surf.get_rect(center=(W // 2, 60)))

    category_colors = {
        "low_concern": (100, 220, 150),
        "monitor": (230, 220, 100),
        "elevated_concern": (240, 160, 80),
        "high_concern": (230, 90, 90),
        "insufficient_data": (150, 150, 150),
    }
    color = category_colors.get(risk_score.category, (200, 200, 200))

    score_surf = score_font.render(f"{risk_score.composite_score:.0f} / 100", True, color)
    screen.blit(score_surf, score_surf.get_rect(center=(W // 2, 150)))

    cat_label = risk_score.category.replace("_", " ").title()
    cat_surf = label_font.render(cat_label, True, color)
    screen.blit(cat_surf, cat_surf.get_rect(center=(W // 2, 200)))

    # horizontal gauge bar
    bar_x, bar_y, bar_w, bar_h = W // 2 - 200, 240, 400, 24
    pygame.draw.rect(screen, (60, 60, 70), (bar_x, bar_y, bar_w, bar_h))
    fill_w = int(bar_w * min(risk_score.composite_score, 100) / 100)
    pygame.draw.rect(screen, color, (bar_x, bar_y, fill_w, bar_h))
    pygame.draw.rect(screen, (255, 255, 255), (bar_x, bar_y, bar_w, bar_h), 2)

    # feature table
    y = 300
    for insight in risk_score.feature_insights:
        line = f"{insight.name}: {insight.value:.3f}  (z={insight.z_score:.2f})"
        line_surf = small_font.render(line, True, (200, 200, 200))
        screen.blit(line_surf, (W // 2 - 250, y))
        y += 28

    prompt_surf = label_font.render("SPACE to continue  |  P to export PDF", True, (150, 150, 150))
    screen.blit(prompt_surf, prompt_surf.get_rect(center=(W // 2, H - 40)))