
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QPushButton, QLineEdit


ICONS = {
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    "sparkles": '<path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3Z"/><path d="m19 14 1.2 2.8L23 18l-2.8 1.2L19 22l-1.2-2.8L15 18l2.8-1.2L19 14Z"/>',
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
    "brain": '<path d="M12 18V5a3 3 0 0 0-5.8-1A4 4 0 0 0 4 11a4 4 0 0 0 3 7h5Z"/><path d="M12 18V5a3 3 0 0 1 5.8-1A4 4 0 0 1 20 11a4 4 0 0 1-3 7h-5Z"/><path d="M8 9h.01M16 9h.01M9 14h.01M15 14h.01"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h8"/>',
    "tasks": '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="m7 9 2 2 4-4M7 16h10"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.7a8 8 0 0 1-1.7 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.7-1l-1.7.7-1.4-2.4 1.4-1.1a8 8 0 0 1 0-2l-1.4-1.1 1.4-2.4 1.7.7a8 8 0 0 1 1.7-1l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.7 1l1.7-.7 1.4 2.4-1.4 1.1a8 8 0 0 1 0 2Z"/>',
    "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
    "edit": '<path d="m15 5 4 4M4 20l4-.8L19 8a2.8 2.8 0 0 0-4-4L4 15Z"/>',
    "refresh": '<path d="M20 7v5h-5M4 17v-5h5"/><path d="M5.5 9A7 7 0 0 1 18 6l2 6M4 12l2 6a7 7 0 0 0 12.5-3"/>',
    "trash": '<path d="M3 6h18M8 6V4h8v2m3 0-1 14H6L5 6m4 4v6m6-6v6"/>',
    "mic": '<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3m-4 0h8"/>',
    "stop": '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    "send": '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
    "broom": '<path d="m15 4 5 5M3 21l9-9m-4 4 4 4M14 3l7 7"/>',
}


def create_icon(name, color="#9295a5", size=64):
    path = ICONS.get(name)

    if not path:
        return QIcon()

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="{size}" height="{size}"
         viewBox="0 0 24 24">
        <g fill="none"
           stroke="{color}"
           stroke-width="1.8"
           stroke-linecap="round"
           stroke-linejoin="round">
            {path}
        </g>
    </svg>
    """

    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()

    return QIcon(pixmap)


def apply_icon_system(widget):
    """Apply matching SVG icons to Zorvex AI interface buttons."""

    if isinstance(widget, QLineEdit):
        return

    accent = "#8b5cf6"

    button_map = {
        "newChatButton": ("plus", "#ffffff"),
        "clearChatButton": ("broom", accent),
        "voiceButton": ("mic", accent),
        "stopButton": ("stop", "#ffffff"),
        "sendButton": ("send", "#ffffff"),
        "messageDeleteButton": ("trash", "#ef646f"),
        "deleteChatButton": ("trash", "#9295a5"),
    }

    nav_map = {
        "AI Control Center": "sparkles",
        "Projects": "folder",
        "Memory": "brain",
        "Files": "file",
        "Tasks": "tasks",
        "Settings": "settings",
        "Copy": "copy",
        "Edit": "edit",
        "Regenerate": "refresh",
    }

    if isinstance(widget, QPushButton):
        object_name = widget.objectName()
        text = widget.text().strip()

        icon_name = None
        icon_color = "#9295a5"

        if object_name in button_map:
            icon_name, icon_color = button_map[object_name]

        elif object_name == "navButton":
            icon_name = nav_map.get(text)

        elif object_name == "messageActionButton":
            icon_name = nav_map.get(text)

        if icon_name:
            widget.setIcon(create_icon(icon_name, icon_color))
            widget.setIconSize(widget.iconSize().expandedTo(
                __import__("PySide6.QtCore", fromlist=["QSize"]).QSize(18, 18)
            ))

    if isinstance(widget, QLineEdit) and not hasattr(
        widget, "_zorvex_search_action"
    ):
        widget._zorvex_search_action = widget.addAction(
            create_icon("search", "#9295a5"),
            QLineEdit.ActionPosition.LeadingPosition
        )

    for child in widget.findChildren(QPushButton):
        apply_icon_system(child)

    for child in widget.findChildren(QLineEdit):
        if not hasattr(child, "_zorvex_search_action"):
            apply_icon_system(child)
