"""Original miniature website layouts, generated as SVG (no external artwork)."""
from html import escape


def preview_svg(index, title, category):
    palettes = [('#f6f1e8', '#242b26', '#c96c46'), ('#eeedf7', '#28274b', '#8270ca'),
                ('#eef4f6', '#133d4a', '#408b9d'), ('#f5eee8', '#423326', '#a66c43'),
                ('#f0f3e9', '#293c2e', '#87995a'), ('#edf2fc', '#233859', '#4b75c5')]
    background, ink, accent = palettes[(category + index // 6) % 6]
    elements = []

    def rect(x, y, width, height, fill, radius=0):
        elements.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>')

    def text(x, y, content, size=16, color=None, weight=400):
        elements.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color or ink}">{escape(content)}</text>')

    def circle(x, y, radius, fill):
        elements.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}"/>')

    rect(0, 0, 720, 480, background)
    rect(34, 32, 652, 416, '#ffffff', 8)
    rect(34, 32, 652, 28, '#f9fafb', 8)
    for x in [48, 58, 68]:
        circle(x, 46, 3, '#cbd5e1')
    text(58, 91, title.split(' — ')[0].upper(), 12, ink, 700)
    text(451, 91, 'ABOUT     WORK     CONTACT', 8)
    if category == 0:
        rect(50, 108, 620, 258, background)
        text(78, 145, 'A BETTER WAY TO CREATE', 9, accent, 700)
        text(78, 194, 'Big ideas.', 37, ink, 700)
        text(78, 237, 'Beautifully simple.', 32, ink, 700)
        text(78, 268, 'Build something that feels like you.', 11)
        rect(78, 290, 126, 31, ink, 4)
        text(94, 310, 'Start your journey  ↗', 10, '#ffffff')
        circle(528, 230, 78, accent)
        rect(459, 170, 101, 138, '#ffffff', 15)
        rect(472, 189, 75, 48, background, 5)
        for row in range(3):
            rect(474, 252 + row * 12, 58 - row * 12, 4, accent, 2)
        for column in range(3):
            rect(78 + column * 196, 390, 160, 5, background)
            text(78 + column * 196, 418, ['Thoughtfully made', 'Easy to customize', 'Ready for your idea'][column], 11)
    elif category == 1:
        text(70, 137, 'INDEPENDENT DESIGNER & CREATIVE', 9, accent, 700)
        text(70, 191, 'Hello, I’m Alex.', 40, ink, 700)
        text(70, 239, 'I shape ideas', 39, ink, 700)
        text(70, 283, 'into experiences.', 34, accent, 700)
        text(70, 326, 'SELECTED WORK / 2026', 10)
        rect(470, 130, 160, 180, background, 80)
        circle(550, 188, 38, accent)
        elements.append(f'<path d="M480 305 Q550 205 620 305Z" fill="{ink}"/>')
        for col in range(3):
            rect(70 + col * 200, 348, 182, 76, [accent, ink, background][col], 4)
            circle(155 + col * 200, 386, 24, ['#ffffff', accent, ink][col])
    elif category == 2:
        rect(50, 110, 620, 241, ink)
        text(79, 151, 'STRATEGY. DESIGN. IMPACT.', 9, '#ffffff')
        text(79, 200, 'We move business', 32, '#ffffff', 700)
        text(79, 243, 'forward.', 41, '#ffffff', 700)
        text(79, 291, 'Discover our approach  →', 12, '#ffffff')
        for col in range(4):
            rect(469 + col * 34, 144 + col * 22, 24, 174 - col * 22, accent, 3)
        for col in range(3):
            text(80 + col * 196, 391, ['01 / Strategy', '02 / Identity', '03 / Digital'][col], 14, ink, 700)
            rect(80 + col * 196, 410, 150, 4, background)
    elif category == 3:
        rect(50, 109, 620, 123, background)
        text(77, 150, 'THE EVERYDAY COLLECTION', 9, accent, 700)
        text(77, 191, 'Less, but better.', 34, ink, 700)
        text(510, 199, 'SHOP NOW  →', 10)
        for col in range(3):
            x = 65 + col * 202
            rect(x, 249, 184, 143, background, 4)
            if col == 0:
                rect(x + 64, 288, 56, 73, accent, 6)
                elements.append(f'<path d="M{x+74} 293 Q{x+92} 251 {x+110} 293" fill="none" stroke="{ink}" stroke-width="5"/>')
            elif col == 1:
                rect(x + 51, 302, 80, 51, ink, 6)
                rect(x + 56, 348, 6, 25, accent)
                rect(x + 119, 348, 6, 25, accent)
                rect(x + 57, 276, 70, 35, accent, 8)
            else:
                elements.append(f'<path d="M{x+75} 285 L{x+108} 285 L{x+123} 358 Q{x+92} 374 {x+60} 358Z" fill="{accent}"/>')
                rect(x + 87, 267, 8, 25, ink)
            text(x, 413, ['Everyday tote', 'The lounge chair', 'Studio ceramics'][col], 11)
    elif category == 4:
        text(70, 145, 'A journal for slower days.', 29, ink, 700)
        text(70, 170, 'STORIES / PLACES / INSPIRATION', 9, accent)
        rect(65, 195, 365, 183, background)
        circle(340, 234, 24, accent)
        elements.append(f'<path d="M65 378 L176 236 L275 347 L343 280 L430 378Z" fill="{ink}"/>')
        elements.append(f'<path d="M65 378 L220 308 L320 378Z" fill="{accent}"/>')
        text(65, 410, 'Finding beauty in the everyday', 16, ink, 700)
        for row in range(3):
            y = 207 + row * 76
            rect(453, y, 68, 57, [accent, ink, background][row], 4)
            text(535, y + 16, ['Quiet mornings', 'Spaces to think', 'A new perspective'][row], 10, ink, 700)
            text(535, y + 38, 'READ STORY  →', 8, accent)
    else:
        rect(50, 109, 113, 319, ink, 4)
        for row, label in enumerate(['Overview', 'Analytics', 'Projects', 'Reports', 'Settings']):
            text(64, 145 + row * 38, label, 10, '#ffffff')
        text(184, 137, 'Workspace overview', 21, ink, 700)
        for col in range(3):
            rect(183 + col * 161, 157, 147, 64, background, 4)
            text(195 + col * 161, 178, ['PROJECTS', 'TASKS', 'COMPLETION'][col], 8)
            text(195 + col * 161, 205, ['24', '128', '86%'][col], 22, ink, 700)
        rect(183, 237, 309, 176, background, 4)
        text(198, 259, 'Activity overview', 11, ink, 700)
        for col, height in enumerate([48, 71, 58, 94, 83, 110, 98]):
            rect(203 + col * 39, 390 - height, 22, height, accent, 3)
        rect(506, 237, 160, 176, background, 4)
        circle(586, 310, 41, accent)
        circle(586, 310, 29, background)
        text(569, 317, '86%', 16, ink, 700)
        text(534, 380, 'Your progress, clearly.', 9)
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 480">' + ''.join(elements) + '</svg>'
