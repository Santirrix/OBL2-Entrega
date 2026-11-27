import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # los tests de la interfaz no abren ventanas
if os.name == "nt":  # sin esto, en Windows el modo offscreen no encuentra las fuentes y mide mal los textos
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
